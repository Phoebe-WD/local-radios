# LocalRadios

Bot de Discord que pone radios chilenas en vivo en un canal de voz:
**Rock & Pop 94.1** y **Radio Corazón 101.3**.

## Comandos

| Comando | Qué hace |
|---|---|
| `/radio estacion:` | Elige la radio y la pone en tu canal de voz |
| `/rock` | Atajo para Rock & Pop 94.1 |
| `/corazon` | Atajo para Radio Corazón 101.3 |
| `/cancion` | Muestra qué canción suena en la radio actual |
| `/stop` | Apaga la radio y sale del canal |

## Despliegue en Discloud (desde GitHub)

1. En Discloud: **Configurações → Integração com GitHub**, conecta tu cuenta y da acceso a este repositorio.
2. **Aplicações → + Upload → GitHub**, elige este repo y la rama `main`.
3. Agrega la variable de entorno `DISCORD_TOKEN` con el token del bot (en el formulario de subida o en **Variables** de la app). **No subas el token al repo.**
4. Discloud lee `discloud.config` (Python, `MAIN=bot.py`, ffmpeg por APT) e instala `requirements.txt`. Cada push a `main` vuelve a desplegar.

## Correr en tu PC (Windows)

1. `pip install -r requirements.txt`
2. Pega el token en `token.txt` (o crea un `.env` a partir de `.env.example`).
3. Doble clic en `Iniciar bot.bat`.

## Agregar otra radio

Si la radio transmite por Triton/StreamTheWorld, suma una entrada en `STATIONS` dentro de `bot.py`.
