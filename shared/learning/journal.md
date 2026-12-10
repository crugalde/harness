# Registro de Aprendizaje Automático (Journal)

## [2026-06-14] Reglas de Formato de Presentación (PPTX)
**Evidencia**: El usuario corrigió explícitamente el formato visual de la presentación generada automáticamente, dictando reglas estrictas.
**Patrón a Fijar**:
- Diapositiva 1 (Portada): Debe contener siempre el título de la presentación y el autor ("Dr. Cristian Ugalde").
- Tipografía: Uso universal de `Calibri`.
- Jerarquía de Tamaños:
  - Títulos: `30 pt`
  - Subtítulos: `26 pt`
  - Contenido (texto o viñetas): `20 pt`
  - Pie de página (Referencias + Autor): `10 pt`
- Distribución de Diapositiva (Contenido):
  - 50% reservado para texto o viñetas.
  - 50% reservado para foto o esquema (extraído directo de los papers o generado a partir de texto).
- Pie de Página: Debe ir alineado a la izquierda.
- Estructura Obligatoria: Toda presentación final debe incluir diapositiva de Conclusión y diapositiva de Bibliografía en formato Vancouver.

**Acción**: Se ha generado el archivo `shared/templates/pptx_rules.json` para que los scripts consuman estas reglas dinámicamente y permitan auto-aprendizaje.

## [2026-06-14] Domótica — hechos de la instalación Home Assistant (subagente `home`)
**Evidencia**: Primera conexión real al HA del usuario (`192.168.4.60:8123`, no `.62` como decía la doc inicial). Prueba exitosa de apagado de "Luz oficina 2do piso".
**Patrón a Fijar**:
- IP correcta de HA: `192.168.4.60` (la `.62` era errónea; corregida en todo el harness).
- **Las luces son entidades `switch`** (Zigbee2MQTT); **no existe dominio `light`**. Usar
  `switch.turn_on`/`switch.turn_off`. 19 luces; mantener de noche `switch.0xa4c138a5bf2c0a9f`
  ("luces exterior"). No hay "luz patio".
- Distinguir luces de **enchufes** (nombre "enchufe") y del bridge Zigbee2MQTT.
- Canal de aviso: `notify.iphone_de_cristian` (accionable). **No hay Telegram.**
- **El REST de `call_service` puede devolver `[]`** ("sin cambios") aunque la acción se aplique
  → siempre verificar releyendo el estado.
**Acción**: La skill `home_assistant` ahora verifica por re-lectura y expone `ha_lights`/
`ha_lights_off` (exclusión de enchufes). Automatización de medianoche en
`agents/home/automations/apagar_luces_medianoche.yaml`.

## [2026-12-10] Domótica — cambio de IP de Home Assistant (subagente `home`)
**Evidencia**: El usuario indicó que HA está ahora en `192.168.4.213` (corrección explícita).
Es la tercera dirección registrada: `.62` (errónea en la doc inicial) → `.60` (verificada
2026-06-14) → `.213`. Aún no verificada por conexión desde la nueva IP.
**Patrón a Fijar**:
- IP actual de HA: `192.168.4.213`. La anterior entrada (`.60`) queda como histórico.
- La IP de HA cambia (probablemente DHCP sin reserva; no confirmado). Ante un fallo de conexión, sospechar primero un
  cambio de IP antes que un token inválido, y recomendar reserva DHCP.
- `HA_BASE_URL` vive en el `.env` local de cada equipo: cambiar el repo no actualiza los `.env`
  ya guardados (Mac, PC Windows); hay que correr `tools/ha_setup.py` en cada uno.
**Acción**: IP actualizada en `tools/ha_setup.py`, `AGENTS.md`, `agents/home/AGENTS.md`,
`skills/home_assistant/SKILL.md`, `README.md` y `_estado.md` del proyecto.
