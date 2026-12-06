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

1. En Discloud, ve a **Configuración → Integración con GitHub**, conecta tu cuenta y da acceso a este repositorio.
2. En **Aplicaciones → + Upload → GitHub**, elige este repo y la rama `main`.
3. Agrega la variable de entorno `DISCORD_TOKEN` con el token del bot (en el formulario de subida o en **Variables** de la app). **No subas el token al repo.**
4. Discloud lee `discloud.config` (Python, `MAIN=bot.py`, ffmpeg por APT) e instala `requirements.txt`. Cada push a `main` vuelve a desplegar.

## Correr en tu PC (Windows)

1. `pip install -r requirements.txt`
2. Pega el token en `token.txt` (o crea un `.env` a partir de `.env.example`).
3. Doble clic en `Iniciar bot.bat`.

## Invitar el bot

El bot solo necesita **Ver canales**, **Conectar** y **Hablar** (valor `3146752`). No le des permisos de administrador.

```
https://discord.com/oauth2/authorize?client_id=1575665900772794440&scope=bot+applications.commands&permissions=3146752
```

Para agregarlo a un servidor hay que ser dueño o tener el permiso **Gestionar servidor** (regla de Discord).

## Problemas comunes

**Alguien escribe `/stop` o `/radio` y el bot no responde.** Si en el chat no aparece "*usuario* ha utilizado /comando", el mensaje se mandó como texto normal y nunca llegó al bot. Pasa cuando esa persona no tiene permiso para usar comandos de apps. Un admin del servidor debe revisar:

1. *Editar canal → Permisos*: `@everyone` (o el rol de la persona) debe tener **Usar comandos de aplicación** en ✅ o neutro, no en ❌. Revisarlo también en *Ajustes del servidor → Roles → @everyone*.
2. *Ajustes del servidor → Integraciones → el bot*: que no esté restringido a ciertos roles o canales.

Al escribir `/` debe aparecer el menú con los comandos del bot; hay que **elegir el comando de la lista** (clic o Tab). Si el menú no aparece aunque el permiso esté bien, reiniciar Discord (Ctrl+R).

**"No pude entrar a *canal*".** El bot no tiene **Conectar** o **Hablar** en ese canal de voz (típico en canales privados). Darle al rol del bot **Ver canal**, **Conectar** y **Hablar** en ese canal.

## Página web

La landing y las páginas legales están en `docs/` y se publican con GitHub Pages (**Settings → Pages → rama `main`, carpeta `/docs`**):

- Inicio: `https://phoebe-wd.github.io/local-radios/`
- Términos: `https://phoebe-wd.github.io/local-radios/legal/terms-of-service.html`
- Privacidad: `https://phoebe-wd.github.io/local-radios/legal/privacy-policy.html`

Pega los links de Términos y Privacidad en el Developer Portal (**General Information → Terms of Service URL / Privacy Policy URL**).

## Agregar otra radio

Si la radio transmite por Triton/StreamTheWorld, suma una entrada en `STATIONS` dentro de `bot.py`.
