# SoundBot — Bot Discord pour jouer des mp3 custom

## Installation (sur n'importe quel PC Windows)

1. **Installer Python 3.10+** depuis https://www.python.org/downloads/ en cochant **"Add Python to PATH"**.
2. **Récupérer le projet** :
   ```
   git clone https://github.com/xpelletier07/VibeBot.git
   ```
   (ou télécharger le ZIP depuis GitHub et le dézipper).
3. **Double-cliquer sur `lancer.bat`**. Au premier lancement :
   - il crée le fichier `.env` et l'ouvre dans le Bloc-notes → colle ton token Discord à la place de
     `colle_ton_token_ici`, enregistre, puis relance `lancer.bat` ;
   - il crée un environnement Python isolé (`.venv`) et installe tout ce qu'il faut, **ffmpeg compris**
     (plus besoin de l'installer à la main ni de toucher au PATH).
4. **Mettre tes sons** `.mp3` dans le dossier `musics/` (créé automatiquement). Pas besoin de relancer le bot
   quand tu en ajoutes.

Si tout va bien, la fenêtre affiche `TonBot#1234 est connecté et prêt.` et le bot apparaît en ligne.

Pour mettre à jour le bot plus tard : `git pull` dans le dossier, puis relancer `lancer.bat`.

Le fichier `.env` ne doit **jamais** être partagé ou publié en ligne — c'est la clé qui contrôle ton bot.

### Ce qui reste propre à chaque machine (non envoyé sur GitHub)
- `.env` (le token), `musics/` (les sons), `playlists.json` et `channels.json` (playlists et salon dédié).
- Si ton ami héberge le bot, il doit donc copier les mp3 dans **son** dossier `musics/` et refaire `!setchannel`.

## Faire tourner le bot sur ton PC **et** chez un ami

Un même token ne doit tourner que sur **un seul PC à la fois** : sinon chaque commande est exécutée deux fois
et les deux copies se battent pour le salon vocal. Deux façons de faire :

- **Un seul bot, un seul hébergeur** (le plus simple) : tu donnes le token à ton ami en privé, il lance le
  bot chez lui, et tu ne le lances chez toi que quand le sien est éteint (pour tester, par exemple).
- **Deux bots** : chacun crée sa propre application sur le Developer Portal (avec son propre token) et
  l'invite sur le serveur. Les deux peuvent alors tourner en même temps — dans ce cas, mets-les sur des
  salons de commandes différents (`!setchannel`) pour qu'ils ne répondent pas aux mêmes messages.

### Installation manuelle (Mac / Linux, ou sans `lancer.bat`)
```
python -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows : .venv\Scripts\pip
cp .env.example .env                          # puis mets ton token dedans
.venv/bin/python main.py
```

## Ajouter le bot à un serveur et lui dédier un salon

1. **Inviter le bot** : sur https://discord.com/developers/applications → ton application → **OAuth2 → URL Generator**.
   Coche le scope `bot`, puis les permissions : *View Channels*, *Send Messages*, *Read Message History*,
   *Connect*, *Speak*. Ouvre l'URL générée et choisis ton serveur.
2. **Créer un salon texte** pour le bot (ex: `#bot-musique`). Si tu veux qu'il ne voie que ce salon,
   donne-lui la permission *Voir le salon* uniquement là.
3. **Dans ce salon**, tape `!setchannel` (il faut la permission *Gérer le serveur*).
   Le bot ignorera ensuite les commandes tapées ailleurs. `!unsetchannel` retire la restriction.
4. Rejoins un salon vocal puis tape `!join` ou `!play ...` dans le salon dédié : le bot te rejoint en vocal.

Le salon choisi est sauvegardé dans `channels.json` (un salon par serveur).

## Utilisation — les commandes

Connecte-toi d'abord à un salon vocal sur Discord, puis tape dans un salon texte :

| Commande | Effet |
|---|---|
| `!setchannel [#salon]` | Définit le salon où le bot écoute les commandes (admin) |
| `!unsetchannel` | Retire cette restriction (admin) |
| `!join` | Le bot rejoint ton salon vocal sans jouer de son |
| `!list` | Affiche tous les mp3 disponibles dans le dossier `musics/` |
| `!play nom_du_fichier` | Joue ce fichier précis (ex: `!play victoire`) |
| `!loop` | Active/désactive la boucle sur la chanson en cours |
| `!playlist` | Joue TOUS les mp3 du dossier à la suite, dans l'ordre alphabétique |
| `!playlist alea` | Pareil mais dans un ordre aléatoire |
| `!pause` | Met la lecture en pause |
| `!resume` | Reprend la lecture après une pause |
| `!skip` | Passe au son suivant (utile en mode playlist) |
| `!stop` | Arrête tout et déconnecte le bot du vocal |

### Playlists personnalisées

Contrairement à `!playlist` (qui joue tout le dossier), ces commandes te permettent de créer tes propres
listes avec seulement les sons que tu choisis, et de leur donner un nom.

| Commande | Effet |
|---|---|
| `!plcreate nom son1 son2 son3` | Crée une nouvelle playlist nommée `nom` avec les sons donnés |
| `!pladd nom son4` | Ajoute un son à une playlist existante |
| `!plremove nom son4` | Retire un son d'une playlist |
| `!pldelete nom` | Supprime complètement une playlist |
| `!pllist` | Affiche la liste de toutes tes playlists créées |
| `!plshow nom` | Affiche le contenu détaillé d'une playlist |
| `!plplay nom` | Joue la playlist `nom`, dans l'ordre où les sons ont été ajoutés |
| `!plplay nom alea` | Joue la playlist `nom` mais dans un ordre aléatoire |

**Exemple concret :**
```
!plcreate soiree victoire fanfare applaudissements
!plplay soiree alea
```
Ça crée une playlist "soiree" avec 3 sons, puis la joue en ordre aléatoire.

Les playlists sont sauvegardées dans un fichier `playlists.json` créé automatiquement à côté de `main.py` —
elles restent donc disponibles même après avoir redémarré le bot.

## Pour garder le bot allumé en permanence

Tant que ton terminal / ton ordinateur reste allumé et que `python main.py` tourne, le bot reste en ligne.
Si tu veux qu'il tourne 24/7 sans garder ton PC allumé, il faudra l'héberger sur un petit serveur
(ex: un Raspberry Pi chez toi, ou un service d'hébergement comme Railway, Render, ou une VPS). C'est une
étape optionnelle à faire plus tard, une fois que le bot fonctionne bien en local.

## Dépannage rapide

- **"Le bot ne rejoint pas le vocal"** → vérifie que PyNaCl est bien installé (`pip install pynacl`), il est
  normalement inclus via `discord.py[voice]`.
- **"Le bot rejoint mais aucun son ne sort"** → relance `lancer.bat` pour réinstaller les dépendances
  (ffmpeg est fourni par le paquet `imageio-ffmpeg`). Tu peux aussi forcer un ffmpeg précis avec
  `FFMPEG_PATH=` dans le `.env`.
- **"Chaque commande est exécutée deux fois"** → le bot tourne sur deux PC avec le même token, éteins-en un.
- **"discord.py ne trouve pas mon message"** → vérifie que l'intent `MESSAGE CONTENT INTENT` est bien activé
  dans le Developer Portal (étape 1).
