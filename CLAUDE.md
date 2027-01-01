# LocalRadios

Bot de Discord (Python, discord.py) que pone radios chilenas en vivo. Todo el bot está en `bot.py`; `docs/` es la página web (GitHub Pages).

## Cuidado con

- **`davey` queda fijo en 0.1.7.** Con 0.2.x y discord.py 2.7.1 el audio no se escucha.
- **No quitar `fec=False` en `vc.play()`.** Con FEC, Opus puede abortar todo el proceso.
- **No usar `vc.move_to()`.** Si falla no lanza error y deja la conexión muerta. Para cambiar de canal: `disconnect(force=True)` y `connect()`.
- **Después de `defer()` siempre hay que responder**, también si algo falla. Si no, Discord se queda en "pensando...".
- `/radio` admite máximo 25 estaciones (límite de Discord).

## Flujo de trabajo

- `main` está protegida: todo entra por PR. Cada merge vuelve a desplegar el bot en Discloud.
- Commits y PRs en inglés. Textos del bot, README y changelog en español.
- Cada cambio que note el usuario se anota en `CHANGELOG.md`, bajo **Sin publicar**.
- Al agregar una radio o un comando, actualizar también las tablas del `README.md`.
- Los pasos para publicar una versión están en el `README.md`, sección **Versiones**.

## Probar

No hay tests automáticos. Los cambios de voz se prueban en un servidor real de Discord: poner una radio, cambiar de estación y cambiar de canal.
