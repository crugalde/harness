# Estado — Integración Home Assistant (subagente `home`)

**Última actualización:** 2026-12-10
**Objetivo:** Agente experto en domótica conectado a Home Assistant + automatizaciones.

## Conexión

- HA en **`http://192.168.4.213:8123`** (indicada por el usuario el 2026-12-10; antes `.60`,
  y la `.62` inicial era errónea). Actualizada en todo el repo. **Aún no verificada** con
  `ha_setup.py status` desde la nueva IP.
- Historial de IPs `.62` → `.60` → `.213`: HA recibe IP por DHCP sin reserva y puede volver
  a cambiar.
- Token Long-Lived Access guardado en `~/.config/harness/.env` (`HA_BASE_URL`, `HA_TOKEN`, chmod 600).
  Ese `.env` es local de cada equipo: el del Mac todavía apunta a la `.60`.
- Diagnóstico: `python tools/ha_setup.py status`.

## Hechos clave de la instalación

- **Las luces son entidades `switch`** (Zigbee2MQTT). NO hay dominio `light`. 19 luces.
- Luz a mantener de noche: `switch.0xa4c138a5bf2c0a9f` ("luces exterior"). No existe "luz patio".
- **Los enchufes NUNCA se apagan** en apagados masivos (regla del usuario). Miden consumo
  (`sensor.<id>_power`, etc.) por si se controlan uno a uno en el futuro.
- Aviso: `notify.iphone_de_cristian` (accionable). No hay Telegram.
- Presencia: `zone.home` (conteo de personas). El REST puede responder `[]` aunque la acción
  se aplique → siempre verificar releyendo estado.

## Hecho hasta ahora

- [x] Subagente `agents/home/AGENTS.md` (registrado en `AGENTS.md` raíz + `loop.py`).
- [x] Skill `skills/home_assistant/` con tools: `ha_states`, `ha_services`, `ha_lights` (leer),
      `ha_call_service`, `ha_lights_off` (gated, excluye enchufes). Verifican por re-lectura.
- [x] Wizard `tools/ha_setup.py` (setup/status).
- [x] 2026-12-10: tool `ha_lights_restore` (gated): lee primero, comandos espaciados 0.3 s,
      espera 2 s, relee y reintenta solo las que siguen mal (3 intentos). Rechaza enchufes,
      no toca `unavailable`. `ha_lights_off` ahora lista las luces que apagó. 15 tests en
      `tests/test_home_assistant.py` contra un HA simulado. **Falta prueba real.**
- [x] 2026-12-10: `ha_lights_off` también reintenta (mismo mecanismo y defaults que
      `ha_lights_restore`). Con ~18 luces encendidas la primera ronda tarda ~7 s
      (antes ~1 s) por el espaciado de 0.3 s. 25 tests en verde.
- [x] Prueba real: apagado de "Luz oficina 2do piso" ✓.
- [x] 3 automatizaciones en `agents/home/automations/` (validadas contra HA: todas las
      entidades existen, ningún enchufe en listas de apagado):
  - `apagar_luces_medianoche.yaml` — 00:00, aviso accionable iPhone, confirmar/5min→apaga
    luces (mantiene exterior).
  - `luces_exterior_con_sol.yaml` — sol bajo→on / sol alto→off de exterior.
  - `nadie_en_casa.yaml` — `zone.home < 1` por 5min → avisa + apaga luces (NO enchufes).

## Pendiente (retomar aquí)

1. **Probar en vivo `ha_lights_restore`** (bug de junio: `switch.0xa4c13822d90872da`, Luz
   oficina 2do piso, no volvió a `on` tras restaurar en ráfaga; hipótesis: comando Zigbee
   perdido). Repetir "apagar varias 10 s y restaurar" y ver si el reporte muestra algún
   "(intento 2)". Si una luz falla los 3 intentos, probablemente no es la ráfaga (revisar la
   señal Zigbee o el router más cercano).
2. Pegar los 3 YAML en HA (UI → Automatizaciones → Editar en YAML) y probar.
3. Probar `apagar_luces_medianoche.yaml` a medianoche (el usuario lo hará).
4. Probar en vivo `ha_lights_off` con reintento: revisar si algún apagado necesita
   "(intento 2)" y si los ~7 s por ronda son aceptables; si no, bajar `spacing_s`.
5. **Fijar reserva DHCP** para HA en el router (o IP estática en HA → Configuración → Sistema
   → Red) en `192.168.4.213`, para que no vuelva a cambiar.
6. **Conectar el PC Windows** (sesión local de Claude Code con Remote Control):
   `py tools\ha_setup.py --url http://192.168.4.213:8123` con un token nuevo "harness-windows",
   luego `py tools\ha_setup.py status`.
7. **Actualizar el `.env` del Mac**: correr `python tools/ha_setup.py` y aceptar la URL nueva
   (mantener el token guardado).

## Siguiente acción

Verificar la conexión en `192.168.4.213` desde el PC Windows (pendiente #6) y fijar la reserva
DHCP (#5). Después, probar en vivo `ha_lights_restore` (#1).
