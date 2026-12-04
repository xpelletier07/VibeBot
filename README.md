# SoundBot — Bot Discord pour jouer des mp3 custom

## Étape 3 — Installer les outils nécessaires sur ton ordinateur

Il te faut deux choses installées sur ta machine :

### a) Python (3.9 ou plus récent)
Télécharge-le sur https://www.python.org/downloads/
Pendant l'installation sur Windows, coche bien la case **"Add Python to PATH"**.

Vérifie l'installation dans un terminal :
```
python --version
```

### b) FFmpeg (obligatoire pour que le bot puisse "streamer" l'audio)
- **Windows** : télécharge une build sur https://www.gyan.dev/ffmpeg/builds/ (choisis "release full"),
  dézippe le dossier, puis ajoute le sous-dossier `bin` à ta variable d'environnement PATH.
- **Mac** : `brew install ffmpeg`
- **Linux (Ubuntu/Debian)** : `sudo apt install ffmpeg`

Vérifie avec :
```
ffmpeg -version
```

## Étape 4 — Installer les librairies Python du bot

Dans le dossier du projet (celui qui contient `main.py`), ouvre un terminal et lance :

```
pip install -r requirements.txt
```

## Étape 5 — Configurer ton token

1. Renomme le fichier `.env.example` en `.env`
2. Ouvre-le et remplace `colle_ton_token_ici` par le token copié à l'étape 1
   (celui du Discord Developer Portal, onglet Bot)

Ce fichier `.env` ne doit **jamais** être partagé ou publié en ligne — c'est la clé qui contrôle ton bot.

## Étape 6 — Ajouter tes sons

Mets simplement tes fichiers `.mp3` dans le dossier `musics/`.
Tu peux en ajouter, en enlever, les renommer à tout moment — pas besoin de relancer le bot pour les nouveaux
fichiers, ils seront détectés à chaque commande `!list` ou `!playlist`.

## Étape 7 — Lancer le bot

```
python main.py
```

Si tout va bien, tu verras dans le terminal :
```
TonBot#1234 est connecté et prêt.
```
Et le bot apparaîtra "en ligne" dans ton serveur Discord.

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
- **"Le bot rejoint mais aucun son ne sort"** → vérifie que ffmpeg est bien accessible depuis le terminal
  (`ffmpeg -version`). Si Windows ne le trouve pas, redémarre ton terminal après avoir modifié le PATH.
- **"discord.py ne trouve pas mon message"** → vérifie que l'intent `MESSAGE CONTENT INTENT` est bien activé
  dans le Developer Portal (étape 1).
