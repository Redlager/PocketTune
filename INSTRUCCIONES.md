# Prompts para usar PocketTune con un agente

Abre el agente desde la carpeta del proyecto y copia uno de estos prompts. El agente debe seguir `AGENTS.md` y usar el flujo existente de PocketTune; no debe inventar comandos de modificación.

## Analizar y optimizar el teléfono

```text
Actúa como agente de PocketTune. Ayúdame a analizar y optimizar mi teléfono Android conectado por ADB, sin root.

Sigue este flujo:
1. Lee AGENTS.md y solo el código necesario para entender el flujo. Comprueba que adb esté instalado y ejecuta `adb devices`. Si no hay un dispositivo autorizado, explícame cómo solucionarlo. Si hay varios, pregúntame cuál usar; no elijas uno por tu cuenta.
2. Usa el flujo interactivo existente de `pocket_tune.py`, que recopila la información y guarda `snapshots/snapshot_PRE.json`. No generes snapshots con un formato distinto.
3. Muéstrame los paquetes coincidentes del preset separados por riesgo (safe, caution y protected) y explica que `safe` no garantiza seguridad universal. Las entradas `caution` y los componentes protegidos nunca deben eliminarse automáticamente. Incluye las tres escalas de animación propuestas en 0.5x.
4. Antes de cualquier cambio, espera mi confirmación explícita. No escribas respuestas por mí ni confirmes automáticamente en la terminal.
5. Si confirmo, permite que el CLI aplique los cambios y espera a que yo pruebe el teléfono. Si digo que algo falla, elige la opción de rollback del CLI mientras siga abierta esta ejecución. Si digo que funciona, permite que capture `snapshots/snapshot_POST.json` y genere `snapshots/evaluation_report.md`.
6. Informa qué se cambió, qué se pudo restaurar y qué archivos se generaron. No afirmes que hubo una mejora de rendimiento si el reporte solo muestra métricas comparativas.

No ejecutes comandos ADB que cambien el dispositivo, ni elijas “sí” en una confirmación, sin mi autorización explícita. Si no puedes mantener la ejecución interactiva abierta para que yo confirme, detente antes de modificar el teléfono y explícame cómo continuar.
```

## Restaurar cambios de PocketTune

```text
Actúa como agente de PocketTune. Quiero restaurar los cambios hechos por PocketTune en mi teléfono Android conectado por ADB.

Primero inspecciona, sin modificar el teléfono:
1. Lee AGENTS.md y localiza los snapshots y backups disponibles.
2. Comprueba `adb devices`. Si no hay un dispositivo autorizado, explícame cómo solucionarlo. Si hay varios, pregúntame cuál usar.
3. Identifica un `snapshot_PRE.json` que corresponda al dispositivo seleccionado y las escalas originales de `window_animation_scale`, `transition_animation_scale` y `animator_duration_scale`.
4. Compara los paquetes activos de ese snapshot con los paquetes activos actuales del mismo dispositivo. Presenta la diferencia como candidatos a restaurar; no asumas que cada paquete ausente fue quitado por PocketTune.
5. Muéstrame las escalas que restaurarías y la lista exacta de paquetes candidatos. Espera mi confirmación explícita antes de ejecutar cualquier restauración.

Solo después de mi confirmación, usa las funciones existentes de PocketTune para restaurar los paquetes aprobados con `cmd package install-existing` y restablecer las escalas al baseline. No reinstales toda la lista de un backup: contiene el inventario completo de paquetes, no solo los eliminados. Al terminar, verifica el estado con consultas ADB de solo lectura y reporta éxitos, fallos y cualquier elemento que requiera intervención manual.

Si no puedes asociar con confianza el snapshot al dispositivo o determinar un baseline válido, no adivines ni cambies nada: explícame qué información falta. No ejecutes comandos de modificación ni confirmes por mí.
```

## Limitación importante del rollback

La opción de rollback del CLI es la más fiable mientras la ejecución original sigue abierta: conserva en memoria los paquetes que logró quitar y restaura las escalas del baseline. Los archivos `backup_packages_*.json` contienen el inventario completo de paquetes previo a una operación, pero no registran cuáles quitó PocketTune ni a qué serial pertenecen. Por eso, una restauración posterior requiere revisar el dispositivo y los snapshots, confirmar los paquetes candidatos y no asumir que el backup es una lista de desinstalaciones.
