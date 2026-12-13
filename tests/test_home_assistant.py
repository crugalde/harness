"""Tests de la skill home_assistant contra un Home Assistant simulado (sin red).

Correr con:  pytest -q tests/test_home_assistant.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

LUZ_OFICINA = "switch.0xa4c13822d90872da"
LUZ_COCINA = "switch.0xcocina"
ENCHUFE = "switch.0xenchufe"
LUZ_CAIDA = "switch.0xcaida"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeHA:
    """HA en memoria. 'drop[eid] = n' ignora los primeros n comandos a esa entidad
    (simula un comando Zigbee perdido); 'http_errors[eid] = n' hace fallar las
    primeras n llamadas de servicio con RuntimeError."""

    def __init__(self) -> None:
        self.db = {
            LUZ_OFICINA: {"state": "off", "name": "Luz oficina 2do piso"},
            LUZ_COCINA: {"state": "off", "name": "Cocina"},
            ENCHUFE: {"state": "off", "name": "Enchufe termomix"},
            LUZ_CAIDA: {"state": "unavailable", "name": "Luz pasillo"},
        }
        self.drop: dict[str, int] = {}
        self.http_errors: dict[str, int] = {}
        self.calls: list[tuple[str, str]] = []
        self.sleeps: list[float] = []

    def states(self, entity_id=None):
        if entity_id is None:
            return [self.states(e) for e in self.db]
        if entity_id not in self.db:
            raise RuntimeError(f"HA HTTP 404 en states/{entity_id}")
        e = self.db[entity_id]
        return {
            "entity_id": entity_id,
            "state": e["state"],
            "attributes": {"friendly_name": e["name"]},
        }

    def call_service(self, domain, service, data=None):
        eid = (data or {}).get("entity_id")
        self.calls.append((f"{domain}.{service}", eid))
        if self.http_errors.get(eid, 0) > 0:
            self.http_errors[eid] -= 1
            raise RuntimeError("HA HTTP 500 en services")
        if self.drop.get(eid, 0) > 0:
            self.drop[eid] -= 1
            return []
        self.db[eid]["state"] = "on" if service == "turn_on" else "off"
        return []


@pytest.fixture()
def ha(monkeypatch):
    mod = _load("ha_skill_tool_test", "skills/home_assistant/tool.py")
    fake = FakeHA()
    monkeypatch.setattr(mod, "states", fake.states)
    monkeypatch.setattr(mod, "call_service", fake.call_service)
    monkeypatch.setattr(mod, "_sleep", fake.sleeps.append)
    return mod, fake


def test_restaura_al_primer_intento(ha):
    mod, fake = ha
    out = mod.ha_lights_restore({"entity_ids": [LUZ_OFICINA, LUZ_COCINA], "state": "on"})
    assert fake.db[LUZ_OFICINA]["state"] == "on"
    assert fake.db[LUZ_COCINA]["state"] == "on"
    assert len(fake.calls) == 2
    assert "Restauradas" in out and "(intento" not in out
    # Comandos espaciados (0.3 s) y espera antes de releer (2 s).
    assert fake.sleeps == [0.3, 2.0]


def test_comando_perdido_se_reintenta(ha):
    mod, fake = ha
    fake.drop[LUZ_OFICINA] = 1  # el primer turn_on se pierde (caso real)
    out = mod.ha_lights_restore({"targets": {LUZ_OFICINA: "on", LUZ_COCINA: "on"}})
    assert fake.db[LUZ_OFICINA]["state"] == "on"
    assert f"{LUZ_OFICINA} → on (intento 2)" in out
    # Solo se reintenta la que falló: 2 comandos en la ronda 1, 1 en la ronda 2.
    assert [eid for _, eid in fake.calls] == [LUZ_OFICINA, LUZ_COCINA, LUZ_OFICINA]


def test_falla_persistente_se_reporta(ha):
    mod, fake = ha
    fake.drop[LUZ_OFICINA] = 99
    out = mod.ha_lights_restore({"targets": {LUZ_OFICINA: "on"}})
    assert len(fake.calls) == 3  # 3 intentos por defecto
    assert "NO quedaron" in out and f"{LUZ_OFICINA} = off (pedido on)" in out


def test_error_http_transitorio_se_reintenta(ha):
    mod, fake = ha
    fake.http_errors[LUZ_COCINA] = 1
    out = mod.ha_lights_restore({"targets": {LUZ_COCINA: "on"}})
    assert fake.db[LUZ_COCINA]["state"] == "on"
    assert "(intento 2)" in out


def test_no_envia_si_ya_esta_bien(ha):
    mod, fake = ha
    out = mod.ha_lights_restore({"targets": {LUZ_OFICINA: "off"}})
    assert fake.calls == []
    assert "Ya estaban bien" in out


def test_rechaza_enchufes_y_no_switch(ha):
    mod, fake = ha
    out = mod.ha_lights_restore({"targets": {ENCHUFE: "on", "light.salon": "on"}})
    assert fake.calls == []
    assert fake.db[ENCHUFE]["state"] == "off"
    assert "Rechazadas" in out and ENCHUFE in out and "light.salon" in out


def test_entidad_inexistente_se_rechaza(ha):
    mod, fake = ha
    out = mod.ha_lights_restore({"targets": {"switch.no_existe": "on"}})
    assert fake.calls == []
    assert "no se pudo leer" in out


def test_no_disponible_no_se_toca(ha):
    mod, fake = ha
    out = mod.ha_lights_restore({"targets": {LUZ_CAIDA: "on"}})
    assert fake.calls == []
    assert "No disponibles" in out


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"entity_ids": [LUZ_OFICINA]},
        {"targets": {LUZ_OFICINA: "encendida"}},
        {"targets": [LUZ_OFICINA]},
    ],
)
def test_entrada_invalida(ha, args):
    mod, fake = ha
    assert mod.ha_lights_restore(args).startswith("ERROR")
    assert fake.calls == []


def test_parametros_acotados(ha):
    mod, fake = ha
    fake.drop[LUZ_OFICINA] = 99
    mod.ha_lights_restore(
        {"targets": {LUZ_OFICINA: "on"}, "attempts": 50, "delay_s": 0, "spacing_s": "x"}
    )
    assert len(fake.calls) == 5  # attempts acotado a 5
    assert set(fake.sleeps) == {0.5}  # delay_s acotado a 0.5


def test_lights_off_lista_las_apagadas(ha):
    mod, fake = ha
    fake.db[LUZ_OFICINA]["state"] = "on"
    fake.db[ENCHUFE]["state"] = "on"
    out = mod.ha_lights_off({})
    assert f"Apagadas 1 de 1 luces: {LUZ_OFICINA}." in out
    assert fake.db[ENCHUFE]["state"] == "on"  # los enchufes nunca se apagan
    assert fake.calls == [("switch.turn_off", LUZ_OFICINA)]


def test_lights_off_respeta_keep(ha):
    mod, fake = ha
    fake.db[LUZ_OFICINA]["state"] = "on"
    fake.db[LUZ_COCINA]["state"] = "on"
    out = mod.ha_lights_off({"keep": [LUZ_COCINA]})
    assert fake.db[LUZ_COCINA]["state"] == "on"
    assert fake.db[LUZ_OFICINA]["state"] == "off"
    assert f"Mantenidas (keep): {LUZ_COCINA}." in out


def test_lights_off_comando_perdido_se_reintenta(ha):
    mod, fake = ha
    fake.db[LUZ_OFICINA]["state"] = "on"
    fake.db[LUZ_COCINA]["state"] = "on"
    fake.drop[LUZ_COCINA] = 1  # el primer turn_off se pierde
    out = mod.ha_lights_off({})
    assert fake.db[LUZ_COCINA]["state"] == "off"
    assert f"{LUZ_COCINA} (intento 2)" in out
    assert "Apagadas 2 de 2 luces" in out
    # Solo se reintenta la que falló.
    assert [eid for _, eid in fake.calls] == [LUZ_OFICINA, LUZ_COCINA, LUZ_COCINA]
    # Comandos espaciados y espera antes de cada relectura.
    assert fake.sleeps == [0.3, 2.0, 2.0]


def test_lights_off_error_http_transitorio_se_reintenta(ha):
    mod, fake = ha
    fake.db[LUZ_OFICINA]["state"] = "on"
    fake.http_errors[LUZ_OFICINA] = 1
    out = mod.ha_lights_off({})
    assert fake.db[LUZ_OFICINA]["state"] == "off"
    assert f"{LUZ_OFICINA} (intento 2)" in out


def test_lights_off_falla_persistente_se_reporta(ha):
    mod, fake = ha
    fake.db[LUZ_OFICINA]["state"] = "on"
    fake.drop[LUZ_OFICINA] = 99
    out = mod.ha_lights_off({"attempts": 2})
    assert len(fake.calls) == 2
    assert "Apagadas 0 de 1 luces" in out
    assert f"NO se apagaron tras 2 intentos: {LUZ_OFICINA} = on" in out


def test_lights_off_sin_luces_encendidas(ha):
    mod, fake = ha
    out = mod.ha_lights_off({})
    assert fake.calls == []
    assert out.startswith("No hay luces encendidas")


def test_restore_es_gated():
    loop = _load("loop_gate_test", "tools/loop.py")
    verdict = loop.guard_tool("ha_lights_restore", {"targets": {LUZ_OFICINA: "on"}})
    assert verdict is not None and verdict.startswith("GATE")
