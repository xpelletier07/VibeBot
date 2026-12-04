import os
import shutil
import json
import random
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv

# ---------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------
load_dotenv()  # charge le fichier .env qui contient ton token

TOKEN = os.getenv("DISCORD_TOKEN")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MUSIC_FOLDER = os.path.join(BASE_DIR, "musics")
os.makedirs(MUSIC_FOLDER, exist_ok=True)


def find_ffmpeg():
    """
    Trouve ffmpeg sur n'importe quelle machine, dans cet ordre :
    1. FFMPEG_PATH dans le .env (si défini)
    2. ffmpeg installé dans le PATH
    3. ffmpeg fourni par le paquet pip imageio-ffmpeg (aucune installation manuelle)
    """
    env_path = os.getenv("FFMPEG_PATH")
    if env_path:
        return env_path
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"  # discord.py affichera une erreur claire si introuvable


FFMPEG_PATH = find_ffmpeg()
PLAYLISTS_FILE = os.path.join(BASE_DIR, "playlists.json")
CHANNELS_FILE = os.path.join(BASE_DIR, "channels.json")  # salon de commandes par serveur
PREFIX = "!"

intents = discord.Intents.default()
intents.message_content = True  # nécessaire pour lire les commandes texte

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

# état par serveur (guild) : loop actif ou non, playlist en cours, etc.
guild_states = {}  # { guild_id: {"loop": bool, "queue": [str], "current": str, "playlist_mode": bool} }


def get_state(guild_id):
    if guild_id not in guild_states:
        guild_states[guild_id] = {
            "loop": False,
            "queue": [],
            "current": None,
            "playlist_mode": False,
        }
    return guild_states[guild_id]


def load_playlists():
    """Charge les playlists personnalisées depuis playlists.json (dict: nom -> liste de fichiers)."""
    if not os.path.isfile(PLAYLISTS_FILE):
        return {}
    with open(PLAYLISTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_playlists(playlists):
    """Sauvegarde les playlists personnalisées dans playlists.json."""
    with open(PLAYLISTS_FILE, "w", encoding="utf-8") as f:
        json.dump(playlists, f, ensure_ascii=False, indent=2)


def load_command_channels():
    """Charge les salons de commandes définis par serveur (dict: guild_id -> channel_id)."""
    if not os.path.isfile(CHANNELS_FILE):
        return {}
    with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_command_channels(channels):
    with open(CHANNELS_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)


async def join_author_voice(ctx):
    """Connecte (ou déplace) le bot dans le salon vocal de l'auteur de la commande."""
    channel = ctx.author.voice.channel
    voice_client = ctx.voice_client
    if voice_client is None:
        voice_client = await channel.connect()
    elif voice_client.channel != channel:
        await voice_client.move_to(channel)
    return voice_client


def list_mp3_files():
    """Retourne la liste des fichiers .mp3 présents dans le dossier musics/"""
    if not os.path.isdir(MUSIC_FOLDER):
        return []
    return sorted(f for f in os.listdir(MUSIC_FOLDER) if f.lower().endswith(".mp3"))


# ---------------------------------------------------------------
# LOGIQUE DE LECTURE
# ---------------------------------------------------------------
def notify(text_channel, message):
    """Envoie un message sur Discord depuis un contexte non-async (le callback 'after')."""
    if text_channel is None:
        return
    try:
        asyncio.run_coroutine_threadsafe(text_channel.send(message), bot.loop)
    except Exception as e:
        print(f"[ERREUR] Impossible d'envoyer le message d'erreur : {e}")


def play_file(voice_client, guild_id, filename, after_callback, text_channel=None):
    """Lance la lecture d'un fichier mp3 précis."""
    filepath = os.path.join(MUSIC_FOLDER, filename)
    print(f"[DEBUG] Tentative de lecture : {filepath}")

    if not os.path.isfile(filepath):
        print(f"[ERREUR] Fichier introuvable : {filepath}")
        notify(text_channel, f"⚠️ Fichier introuvable, lecture annulée : `{filename}`")
        return

    try:
        source = discord.FFmpegPCMAudio(filepath, executable=FFMPEG_PATH)
    except Exception as e:
        print(f"[ERREUR] Impossible de créer la source audio pour {filepath} : {e}")
        notify(text_channel, f"⚠️ Impossible de lire `{filename}` (ffmpeg introuvable ou fichier corrompu). "
                              f"Détail : {e}")
        return

    state = get_state(guild_id)
    state["current"] = filename
    voice_client.play(source, after=after_callback)


def make_after_callback(voice_client, guild_id, text_channel, loop_ref):
    """
    Cette fonction est appelée automatiquement par discord.py quand
    la lecture d'un fichier se termine. Elle décide quoi faire ensuite :
    - rejouer la même chanson (mode boucle)
    - jouer la suivante dans la playlist
    - ou s'arrêter
    """
    def after(error):
        if error:
            print(f"Erreur de lecture : {error}")
            notify(text_channel, f"⚠️ Erreur pendant la lecture : {error}")

        state = get_state(guild_id)

        # Mode boucle : on rejoue la même chanson
        if state["loop"] and state["current"]:
            play_file(
                voice_client,
                guild_id,
                state["current"],
                make_after_callback(voice_client, guild_id, text_channel, loop_ref),
                text_channel=text_channel,
            )
            return

        # Mode playlist : on passe à la suivante s'il y en a
        if state["playlist_mode"] and state["queue"]:
            next_song = state["queue"].pop(0)
            play_file(
                voice_client,
                guild_id,
                next_song,
                make_after_callback(voice_client, guild_id, text_channel, loop_ref),
                text_channel=text_channel,
            )
            return

        # Sinon, plus rien à jouer
        state["current"] = None
        state["playlist_mode"] = False

    return after


# ---------------------------------------------------------------
# COMMANDES
# ---------------------------------------------------------------
@bot.event
async def on_ready():
    print(f"{bot.user} est connecté et prêt.")


@bot.check
async def only_in_command_channel(ctx):
    """
    Si un salon de commandes a été défini pour ce serveur (via !setchannel),
    le bot ignore les commandes tapées ailleurs.
    Les commandes !setchannel / !unsetchannel restent utilisables partout
    pour pouvoir (re)configurer le bot.
    """
    if ctx.guild is None:
        return False  # pas de commandes en message privé
    if ctx.command and ctx.command.name in ("setchannel", "unsetchannel"):
        return True
    channel_id = load_command_channels().get(str(ctx.guild.id))
    return channel_id is None or ctx.channel.id == channel_id


@bot.command(name="setchannel")
@commands.has_permissions(manage_guild=True)
async def setchannel(ctx, salon: discord.TextChannel = None):
    """
    Définit le salon où le bot écoute les commandes (réservé aux admins).
    Utilisation : !setchannel            -> le salon actuel
                  !setchannel #bot-musique
    """
    salon = salon or ctx.channel
    channels = load_command_channels()
    channels[str(ctx.guild.id)] = salon.id
    save_command_channels(channels)
    await ctx.send(f"✅ Je n'écouterai désormais les commandes que dans {salon.mention}.")


@bot.command(name="unsetchannel")
@commands.has_permissions(manage_guild=True)
async def unsetchannel(ctx):
    """Retire la restriction de salon : les commandes marchent à nouveau partout."""
    channels = load_command_channels()
    channels.pop(str(ctx.guild.id), None)
    save_command_channels(channels)
    await ctx.send("✅ Restriction retirée, j'écoute les commandes dans tous les salons.")


@bot.command(name="join")
async def join(ctx):
    """Fait venir le bot dans ton salon vocal sans jouer de son."""
    if ctx.author.voice is None:
        await ctx.send("Tu dois être connecté à un salon vocal pour utiliser cette commande.")
        return
    voice_client = await join_author_voice(ctx)
    await ctx.send(f"🔊 Connecté à **{voice_client.channel.name}**.")


@bot.event
async def on_command_error(ctx, error):
    """
    Attrape les erreurs courantes pour éviter que le bot plante et pour
    donner un message clair à l'utilisateur sur Discord plutôt qu'un
    traceback illisible dans le terminal.
    """
    if isinstance(error, commands.CommandNotFound):
        # quelqu'un a tapé une commande qui n'existe pas -> on ignore silencieusement
        return

    if isinstance(error, commands.MissingPermissions):
        await ctx.send("Il faut la permission **Gérer le serveur** pour utiliser cette commande.")
        return

    if isinstance(error, commands.CheckFailure):
        # commande tapée hors du salon dédié -> on ignore silencieusement
        return

    if isinstance(error, commands.ChannelNotFound):
        await ctx.send("Salon introuvable. Mentionne-le avec `#nom-du-salon`.")
        return

    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(
            f"Il manque un argument pour cette commande (`{error.param.name}`). "
            f"Tape `!help {ctx.command.qualified_name}` ou vérifie l'exemple dans le README."
        )
        return

    if isinstance(error, commands.BadArgument):
        await ctx.send("Un des arguments donnés n'est pas valide. Vérifie l'orthographe et réessaie.")
        return

    if isinstance(error, commands.CommandInvokeError) and isinstance(error.original, discord.ClientException):
        await ctx.send(f"Erreur : {error.original}")
        return

    # Pour toute autre erreur imprévue : on l'affiche dans le terminal pour debug,
    # et on avertit l'utilisateur sans faire planter le bot.
    print(f"Erreur non gérée dans la commande '{ctx.command}': {error}")
    await ctx.send("Une erreur est survenue en exécutant cette commande.")


@bot.command(name="list")
async def list_sounds(ctx):
    """Affiche tous les mp3 disponibles dans le dossier musics/"""
    files = list_mp3_files()
    if not files:
        await ctx.send("Aucun fichier mp3 trouvé dans le dossier `musics/`.")
        return
    formatted = "\n".join(f"- {f}" for f in files)
    await ctx.send(f"**Sons disponibles :**\n{formatted}")


@bot.command(name="play")
async def play(ctx, *, nom: str = None):
    """
    Joue un fichier mp3 précis.
    Utilisation : !play nom_du_fichier   (avec ou sans .mp3)
    """
    if ctx.author.voice is None:
        await ctx.send("Tu dois être connecté à un salon vocal pour utiliser cette commande.")
        return

    if nom is None:
        await ctx.send("Utilisation : `!play nom_du_fichier` (voir `!list` pour la liste)")
        return

    if not nom.lower().endswith(".mp3"):
        nom += ".mp3"

    filepath = os.path.join(MUSIC_FOLDER, nom)
    if not os.path.isfile(filepath):
        await ctx.send(f"Fichier `{nom}` introuvable. Utilise `!list` pour voir les fichiers disponibles.")
        return

    voice_client = await join_author_voice(ctx)

    state = get_state(ctx.guild.id)
    state["playlist_mode"] = False
    state["loop"] = False

    if voice_client.is_playing():
        voice_client.stop()

    play_file(
        voice_client,
        ctx.guild.id,
        nom,
        make_after_callback(voice_client, ctx.guild.id, ctx.channel, state),
        text_channel=ctx.channel,
    )
    await ctx.send(f"🎵 Lecture de **{nom}**")


@bot.command(name="loop")
async def loop_song(ctx):
    """Active/désactive la boucle sur la chanson en cours."""
    state = get_state(ctx.guild.id)
    if not state["current"]:
        await ctx.send("Aucune chanson n'est en train de jouer.")
        return
    state["loop"] = not state["loop"]
    statut = "activée 🔁" if state["loop"] else "désactivée"
    await ctx.send(f"Boucle {statut} pour **{state['current']}**")


@bot.command(name="playlist")
async def playlist(ctx, mode: str = "ordre"):
    """
    Joue tous les mp3 du dossier musics/ à la suite.
    Utilisation : !playlist          -> dans l'ordre alphabétique
                  !playlist alea     -> ordre aléatoire
    """
    if ctx.author.voice is None:
        await ctx.send("Tu dois être connecté à un salon vocal pour utiliser cette commande.")
        return

    files = list_mp3_files()
    if not files:
        await ctx.send("Aucun fichier mp3 trouvé dans le dossier `musics/`.")
        return

    if mode.lower() in ("alea", "aleatoire", "random", "shuffle"):
        random.shuffle(files)

    voice_client = await join_author_voice(ctx)

    state = get_state(ctx.guild.id)
    state["loop"] = False
    state["playlist_mode"] = True
    state["queue"] = files[1:]  # le reste de la liste
    first_song = files[0]

    if voice_client.is_playing():
        voice_client.stop()

    play_file(
        voice_client,
        ctx.guild.id,
        first_song,
        make_after_callback(voice_client, ctx.guild.id, ctx.channel, state),
        text_channel=ctx.channel,
    )
    await ctx.send(f"📀 Lecture de la playlist ({len(files)} sons), en commençant par **{first_song}**")


@bot.command(name="pause")
async def pause(ctx):
    """Met la lecture en pause."""
    voice_client = ctx.voice_client
    if voice_client is None or not voice_client.is_playing():
        await ctx.send("Rien n'est en train de jouer.")
        return
    voice_client.pause()
    await ctx.send("⏸️ Lecture mise en pause.")


@bot.command(name="resume")
async def resume(ctx):
    """Reprend la lecture après une pause."""
    voice_client = ctx.voice_client
    if voice_client is None or not voice_client.is_paused():
        await ctx.send("Rien n'est en pause.")
        return
    voice_client.resume()
    await ctx.send("▶️ Lecture reprise.")


@bot.command(name="plcreate")
async def plcreate(ctx, nom: str, *, fichiers: str = None):
    """
    Crée une playlist personnalisée avec une liste de fichiers.
    Utilisation : !plcreate soiree son1 son2 son3
    """
    if fichiers is None:
        await ctx.send("Utilisation : `!plcreate nom_playlist fichier1 fichier2 ...`")
        return

    noms = fichiers.split()
    valides, manquants = [], []
    for f in noms:
        if not f.lower().endswith(".mp3"):
            f += ".mp3"
        if os.path.isfile(os.path.join(MUSIC_FOLDER, f)):
            valides.append(f)
        else:
            manquants.append(f)

    if not valides:
        await ctx.send("Aucun des fichiers donnés n'existe dans `musics/`. Vérifie avec `!list`.")
        return

    playlists = load_playlists()
    playlists[nom] = valides
    save_playlists(playlists)

    msg = f"✅ Playlist **{nom}** créée avec {len(valides)} son(s)."
    if manquants:
        msg += f"\n⚠️ Introuvables et ignorés : {', '.join(manquants)}"
    await ctx.send(msg)


@bot.command(name="pladd")
async def pladd(ctx, nom: str, fichier: str):
    """Ajoute un son à une playlist existante. Utilisation : !pladd soiree son4"""
    playlists = load_playlists()
    if nom not in playlists:
        await ctx.send(f"La playlist **{nom}** n'existe pas. Utilise `!plcreate` pour en créer une.")
        return
    if not fichier.lower().endswith(".mp3"):
        fichier += ".mp3"
    if not os.path.isfile(os.path.join(MUSIC_FOLDER, fichier)):
        await ctx.send(f"Fichier `{fichier}` introuvable dans `musics/`.")
        return

    playlists[nom].append(fichier)
    save_playlists(playlists)
    await ctx.send(f"➕ **{fichier}** ajouté à la playlist **{nom}**.")


@bot.command(name="plremove")
async def plremove(ctx, nom: str, fichier: str):
    """Retire un son d'une playlist. Utilisation : !plremove soiree son4"""
    playlists = load_playlists()
    if nom not in playlists:
        await ctx.send(f"La playlist **{nom}** n'existe pas.")
        return
    if not fichier.lower().endswith(".mp3"):
        fichier += ".mp3"
    if fichier not in playlists[nom]:
        await ctx.send(f"**{fichier}** n'est pas dans la playlist **{nom}**.")
        return

    playlists[nom].remove(fichier)
    save_playlists(playlists)
    await ctx.send(f"➖ **{fichier}** retiré de la playlist **{nom}**.")


@bot.command(name="pldelete")
async def pldelete(ctx, nom: str):
    """Supprime complètement une playlist. Utilisation : !pldelete soiree"""
    playlists = load_playlists()
    if nom not in playlists:
        await ctx.send(f"La playlist **{nom}** n'existe pas.")
        return
    del playlists[nom]
    save_playlists(playlists)
    await ctx.send(f"🗑️ Playlist **{nom}** supprimée.")


@bot.command(name="pllist")
async def pllist(ctx):
    """Affiche toutes les playlists personnalisées créées."""
    playlists = load_playlists()
    if not playlists:
        await ctx.send("Aucune playlist créée pour le moment. Utilise `!plcreate` pour en faire une.")
        return
    lignes = [f"- **{nom}** ({len(fichiers)} son(s))" for nom, fichiers in playlists.items()]
    await ctx.send("**Playlists disponibles :**\n" + "\n".join(lignes))


@bot.command(name="plshow")
async def plshow(ctx, nom: str):
    """Affiche le contenu détaillé d'une playlist. Utilisation : !plshow soiree"""
    playlists = load_playlists()
    if nom not in playlists:
        await ctx.send(f"La playlist **{nom}** n'existe pas.")
        return
    fichiers = playlists[nom]
    if not fichiers:
        await ctx.send(f"La playlist **{nom}** est vide.")
        return
    formatted = "\n".join(f"{i + 1}. {f}" for i, f in enumerate(fichiers))
    await ctx.send(f"**Contenu de {nom} :**\n{formatted}")


@bot.command(name="plplay")
async def plplay(ctx, nom: str, mode: str = "ordre"):
    """
    Joue une playlist personnalisée.
    Utilisation : !plplay soiree        -> dans l'ordre où les sons ont été ajoutés
                  !plplay soiree alea   -> ordre aléatoire
    """
    if ctx.author.voice is None:
        await ctx.send("Tu dois être connecté à un salon vocal pour utiliser cette commande.")
        return

    playlists = load_playlists()
    if nom not in playlists or not playlists[nom]:
        await ctx.send(f"La playlist **{nom}** n'existe pas ou est vide. Vérifie avec `!pllist`.")
        return

    fichiers = [f for f in playlists[nom] if os.path.isfile(os.path.join(MUSIC_FOLDER, f))]
    if not fichiers:
        await ctx.send(f"Aucun des fichiers de **{nom}** n'existe encore dans `musics/`.")
        return

    est_alea = mode.lower() in ("alea", "aleatoire", "random", "shuffle")
    if est_alea:
        random.shuffle(fichiers)

    voice_client = await join_author_voice(ctx)

    state = get_state(ctx.guild.id)
    state["loop"] = False
    state["playlist_mode"] = True
    state["queue"] = fichiers[1:]
    premier = fichiers[0]

    if voice_client.is_playing():
        voice_client.stop()

    play_file(
        voice_client,
        ctx.guild.id,
        premier,
        make_after_callback(voice_client, ctx.guild.id, ctx.channel, state),
        text_channel=ctx.channel,
    )
    suffixe = " (aléatoire)" if est_alea else ""
    await ctx.send(f"📀 Lecture de la playlist **{nom}**{suffixe} ({len(fichiers)} sons), en commençant par **{premier}**")


@bot.command(name="skip")
async def skip(ctx):
    """Passe à la chanson suivante (utile en mode playlist)."""
    voice_client = ctx.voice_client
    if voice_client is None or not voice_client.is_playing():
        await ctx.send("Rien n'est en train de jouer.")
        return
    voice_client.stop()  # déclenche automatiquement le callback "after"
    await ctx.send("⏭️ Chanson suivante.")


@bot.command(name="stop")
async def stop(ctx):
    """Arrête la lecture (et la boucle) et déconnecte le bot du vocal."""
    voice_client = ctx.voice_client
    state = get_state(ctx.guild.id)
    state["loop"] = False
    state["playlist_mode"] = False
    state["queue"] = []
    state["current"] = None

    if voice_client is not None:
        if voice_client.is_playing():
            voice_client.stop()
        await voice_client.disconnect()
        await ctx.send("⏹️ Lecture arrêtée, bot déconnecté du vocal.")
    else:
        await ctx.send("Le bot n'est pas connecté à un salon vocal.")


if not TOKEN:
    raise SystemExit("DISCORD_TOKEN manquant : copie .env.example en .env et colle ton token dedans.")

bot.run(TOKEN)