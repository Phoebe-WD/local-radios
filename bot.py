"""Bot de Discord que pone radios chilenas en vivo en un canal de voz.

Comandos:  /radio <estación> -> entra a tu canal de voz y pone la estación elegida
           /rock             -> atajo para Rock & Pop 94.1
           /corazon          -> atajo para Radio Corazón 101.3
           /los40            -> atajo para Los 40 101.7
           /disney           -> atajo para Radio Disney 95.3
           /biobio           -> atajo para Radio Bío Bío 99.7
           /carabineros      -> atajo para Radio Carabineros
           /stop             -> sale del canal
           /cancion          -> muestra qué canción suena en la estación actual
El token se lee de la variable de entorno DISCORD_TOKEN (o de un archivo .env).
En tu PC también sirve el archivo token.txt junto a este archivo. Nunca lo subas a GitHub.
"""
import asyncio
import logging
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import aiohttp
import discord
import imageio_ffmpeg
from discord import app_commands
from dotenv import load_dotenv

# Para agregar otra radio basta con sumar una entrada aquí: aparece sola en /radio (máximo 25).
# "mount": radio de Triton/StreamTheWorld, con datos de la canción.
# "url":   señal directa, sin datos de la canción.
STATIONS = {
    "rock": {"name": "Rock & Pop 94.1", "mount": "ROCK_AND_POP", "emoji": "🤘", "color": 0xE4002B},
    "corazon": {"name": "Radio Corazón 101.3", "mount": "CORAZON", "emoji": "❤️", "color": 0xFF2D7A},
    "los40": {"name": "Los 40 101.7", "mount": "LOS40_CHILE", "emoji": "🎧", "color": 0xF7A600},
    "disney": {"name": "Radio Disney 95.3", "url": "https://mdstrm.com/audio/67fe714d82a1ac0e129ae3cc/live.m3u8",
               "emoji": "✨", "color": 0x1E6FFF},
    "biobio": {"name": "Radio Bío Bío 99.7", "url": "https://unlimited3-cl.dps.live/biobiosantiago/mp3/icecast.audio",
               "emoji": "📰", "color": 0x0072BC},
    "carabineros": {"name": "Radio Carabineros", "url": "https://streaming.prositel.cl/8374/stream",
                    "emoji": "🚓", "color": 0x1B8A4B},
    # ADN es de Triton, pero sus datos de canción quedan desactualizados por horas
    "adn": {"name": "ADN 91.7", "url": "https://playerservices.streamtheworld.com/api/livestream-redirect/ADN.mp3",
            "emoji": "🎙️", "color": 0x00A3E0},
    "pudahuel": {"name": "Radio Pudahuel 90.5", "mount": "PUDAHUEL", "emoji": "💃", "color": 0xE8412A},
    "futuro": {"name": "Radio Futuro 88.9", "mount": "FUTURO", "emoji": "🎸", "color": 0xC1121F},
    "concierto": {"name": "Radio Concierto 88.5", "mount": "CONCIERTO", "emoji": "📻", "color": 0x8E5CF7},
    "activa": {"name": "Radio Activa 92.5", "mount": "ACTIVA", "emoji": "🔥", "color": 0xFF6B00},
    "fmdos": {"name": "FM Dos 98.5", "mount": "FMDOS", "emoji": "💜", "color": 0xB565D9},
    "imagina": {"name": "Radio Imagina 88.1", "mount": "IMAGINA", "emoji": "🌙", "color": 0x2FA8A0},
    "cooperativa": {"name": "Radio Cooperativa 93.3", "url": "https://unlimited3-cl.dps.live/cooperativafm/mp3/icecast.audio",
                    "emoji": "🗞️", "color": 0xD62828},
}
DEFAULT_STATION = "rock"
STREAM_URL = "https://playerservices.streamtheworld.com/api/livestream-redirect/{mount}.mp3"
NOW_PLAYING_URL = ("https://np.tritondigital.com/public/nowplaying"
                   "?mountName={mount}&numberToFetch=1&eventType=track")
FFMPEG = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()   # en Discloud usa el del sistema
FFMPEG_BEFORE = "-reconnect 1 -reconnect_streamed 1 -reconnect_on_network_error 1 -reconnect_delay_max 5"
VOLUME = 0.5

HERE = Path(__file__).resolve().parent
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("rockandpop")

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)
wanted: set[int] = set()          # servidores donde el usuario quiere que siga sonando
current: dict[int, str] = {}      # estación elegida en cada servidor
last_station = DEFAULT_STATION    # la última que se puso (para el estado del bot)


def stream_url(station: str) -> str:
    st = STATIONS[station]
    return st.get("url") or STREAM_URL.format(mount=st["mount"])


async def now_playing(station: str) -> dict | None:
    """Pregunta a Triton qué canción suena. Devuelve dict con title/artist/album/cover."""
    mount = STATIONS[station].get("mount")
    if not mount:
        return None
    url = NOW_PLAYING_URL.format(mount=mount)
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(url, timeout=aiohttp.ClientTimeout(total=8)) as r:
                root = ET.fromstring(await r.text())
        info = root.find("nowplaying-info")
        if info is None:
            return None
        p = {e.get("name"): (e.text or "").strip() for e in info.findall("property")}
        return {"title": p.get("cue_title", ""), "artist": p.get("track_artist_name", ""),
                "album": p.get("track_album_name", ""), "cover": p.get("track_cover_url", "")}
    except Exception as e:
        log.warning("No se pudo leer la canción actual: %s", e)
        return None


class RadioSource(discord.PCMVolumeTransformer):
    """Audio de la radio que se puede retirar para que su hilo no use el encoder del stream siguiente."""
    retired = False

    def retire(self) -> None:
        self.retired = True

    def read(self) -> bytes:
        data = super().read()
        return b"" if self.retired else data


def start_stream(vc: discord.VoiceClient) -> None:
    station = current.get(vc.guild.id, DEFAULT_STATION)
    source = RadioSource(
        discord.FFmpegPCMAudio(stream_url(station), executable=FFMPEG, before_options=FFMPEG_BEFORE, options="-vn"),
        volume=VOLUME)

    def after(err):
        if err:
            log.warning("El stream se cortó: %s", err)
        # si nadie pidió /stop, vuelve a conectar la radio
        if vc.guild.id in wanted and vc.is_connected():
            asyncio.run_coroutine_threadsafe(restart_later(vc), client.loop)

    vc.play(source, after=after, fec=False)   # con FEC, Opus usa SILK, que puede abortar todo el proceso


async def restart_later(vc: discord.VoiceClient) -> None:
    await asyncio.sleep(3)
    if vc.guild.id in wanted and vc.is_connected() and not vc.is_playing():
        log.info("Reconectando la radio en %s", vc.guild.name)
        start_stream(vc)


async def play_station(inter: discord.Interaction, station: str) -> None:
    global last_station
    if not isinstance(inter.user, discord.Member) or not inter.user.voice or not inter.user.voice.channel:
        await inter.response.send_message("Entra primero a un canal de voz 🎧", ephemeral=True)
        return
    await inter.response.defer(thinking=True)
    channel = inter.user.voice.channel
    vc = inter.guild.voice_client
    try:
        # move_to() no avisa si falla y puede dejar la conexión muerta: es más seguro salir y volver a entrar
        if vc and (vc.channel != channel or not vc.is_connected()):
            await vc.disconnect(force=True)
            vc = None
        if vc is None:
            vc = await channel.connect(self_deaf=True)
        wanted.add(inter.guild.id)
        current[inter.guild.id] = station
        last_station = station
        if vc.is_playing():
            vc.source.retire()
            vc.stop()   # el after() no reinicia porque lo hacemos aquí mismo
        start_stream(vc)
    except Exception as e:
        log.exception("No pude poner la radio")
        await inter.followup.send(f"No pude poner la radio en **{channel.name}**: {e}")
        return
    st = STATIONS[station]
    np = await now_playing(station)
    extra = f"\n🎵 Sonando: **{np['title']}** — {np['artist']}" if np and np["title"] else ""
    await inter.followup.send(f"{st['emoji']} **{st['name']}** en vivo en **{channel.name}**{extra}")


@tree.command(name="radio", description="Elige qué radio poner en tu canal de voz")
@app_commands.describe(estacion="La estación que quieres escuchar")
@app_commands.choices(estacion=[
    app_commands.Choice(name=st["name"], value=key) for key, st in STATIONS.items()
])
async def radio(inter: discord.Interaction, estacion: app_commands.Choice[str]):
    await play_station(inter, estacion.value)


@tree.command(name="rock", description="Pone Rock & Pop 94.1 en vivo en tu canal de voz")
async def rock(inter: discord.Interaction):
    await play_station(inter, "rock")


@tree.command(name="corazon", description="Pone Radio Corazón 101.3 en vivo en tu canal de voz")
async def corazon(inter: discord.Interaction):
    await play_station(inter, "corazon")


@tree.command(name="los40", description="Pone Los 40 101.7 en vivo en tu canal de voz")
async def los40(inter: discord.Interaction):
    await play_station(inter, "los40")


@tree.command(name="disney", description="Pone Radio Disney 95.3 en vivo en tu canal de voz")
async def disney(inter: discord.Interaction):
    await play_station(inter, "disney")


@tree.command(name="biobio", description="Pone Radio Bío Bío 99.7 en vivo en tu canal de voz")
async def biobio(inter: discord.Interaction):
    await play_station(inter, "biobio")


@tree.command(name="carabineros", description="Pone Radio Carabineros en vivo en tu canal de voz")
async def carabineros(inter: discord.Interaction):
    await play_station(inter, "carabineros")


@tree.command(name="stop", description="Apaga la radio y sale del canal de voz")
async def stop(inter: discord.Interaction):
    wanted.discard(inter.guild.id)
    vc = inter.guild.voice_client
    if vc:
        vc.stop()
        await vc.disconnect()
        await inter.response.send_message("📴 Radio apagada.")
    else:
        await inter.response.send_message("No estoy en ningún canal.", ephemeral=True)


@tree.command(name="cancion", description="Muestra qué canción está sonando en la radio actual")
async def cancion(inter: discord.Interaction):
    await inter.response.defer()
    station = current.get(inter.guild.id, DEFAULT_STATION)
    st = STATIONS[station]
    np = await now_playing(station)
    if not np or not np["title"]:
        await inter.followup.send("Ahora mismo no hay información de la canción (puede ser tanda o locución).")
        return
    emb = discord.Embed(title=np["title"], description=np["artist"], color=st["color"])
    if np["album"]:
        emb.add_field(name="Álbum", value=np["album"], inline=False)
    if np["cover"]:
        emb.set_thumbnail(url=np["cover"])
    emb.set_footer(text=f"{st['name']} en vivo")
    await inter.followup.send(embed=emb)


async def status_loop():
    """Pone la canción actual en el estado del bot ('Escuchando ...')."""
    await client.wait_until_ready()
    last = None
    while not client.is_closed():
        np = await now_playing(last_station)
        name = STATIONS[last_station]["name"]
        text = f"{np['title']} — {np['artist']}" if np and np["title"] else name
        if text != last:
            await client.change_presence(activity=discord.Activity(
                type=discord.ActivityType.listening, name=text[:120]))
            last = text
        await asyncio.sleep(30)


@client.event
async def on_ready():
    # registra los comandos en cada servidor (así aparecen al instante)
    for g in client.guilds:
        tree.copy_global_to(guild=g)
        await tree.sync(guild=g)
    log.info("Conectado como %s en %d servidor(es). Comandos: /radio /rock /corazon /los40 /disney /biobio /carabineros /stop /cancion", client.user, len(client.guilds))
    if not hasattr(client, "_status_task"):
        client._status_task = client.loop.create_task(status_loop())


@client.event
async def on_guild_join(guild: discord.Guild):
    tree.copy_global_to(guild=guild)
    await tree.sync(guild=guild)
    log.info("Entré a un servidor nuevo: %s", guild.name)


@client.event
async def on_voice_state_update(member, before, after):
    # si lo sacan del canal a mano, deja de intentar reconectar
    if member.id == client.user.id and before.channel and not after.channel:
        wanted.discard(member.guild.id)


def get_token() -> str:
    load_dotenv(HERE / ".env")
    token = os.getenv("DISCORD_TOKEN", "").strip()
    token_file = HERE / "token.txt"
    if not token and token_file.exists():
        token = token_file.read_text(encoding="utf-8").strip()
    return "" if token.startswith("PEGA") else token


def pause() -> None:
    # en el hosting no hay teclado: input() fallaría, así que solo esperamos en una consola real
    if os.isatty(0):
        input("Presiona Enter para salir...")


def main():
    token = get_token()
    if not token:
        print("\nFalta el token del bot.\nDefine la variable DISCORD_TOKEN (en Discloud: Variables de la app) "
              "o, en tu PC, pega el token en token.txt.\n")
        pause()
        return
    try:
        client.run(token, log_handler=None)
    except discord.LoginFailure:
        print("\nEl token no es válido. Genera uno nuevo con 'Reset Token' en el Developer Portal.\n")
        pause()


if __name__ == "__main__":
    main()
