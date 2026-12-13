<div align="center">

# QR Maker

**Des QR codes qui vous ressemblent.**
*Offline desktop QR code generator: 8 content types, custom styles, central logo, PNG and SVG export.*

[![CI](https://github.com/WalTho/qr_maker/actions/workflows/ci.yml/badge.svg)](https://github.com/WalTho/qr_maker/actions/workflows/ci.yml)
[![Dernière version](https://img.shields.io/github/v/release/WalTho/qr_maker?style=flat-square&color=b08d57&label=version)](https://github.com/WalTho/qr_maker/releases/latest)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-GUI-41CD52?style=flat-square&logo=qt&logoColor=white)
![Hors ligne](https://img.shields.io/badge/100%25-hors%20ligne-b08d57?style=flat-square)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-b08d57?style=flat-square&logo=buymeacoffee&logoColor=0a110e)](https://buymeacoffee.com/walto)

<img src="docs/screenshots/01-light.png" alt="QR Maker, thème clair" width="860">

</div>

---

## Pourquoi QR Maker ?

Les générateurs de QR codes en ligne envoient vos données à un serveur, ajoutent de la publicité
ou réclament un abonnement. **QR Maker tourne sur votre ordinateur, sans aucune requête réseau** :
le mot de passe WiFi, la carte de visite ou le lien d'un client ne quittent jamais votre machine.

- **8 types de contenu** : lien / texte, appel, SMS, e-mail, contact (vCard), WiFi, lieu (GPS), événement (iCal).
- **Aperçu en direct** pendant la saisie, avec validation claire des champs.
- **Personnalisation complète** : couleurs, forme des modules, logo au centre, fond transparent.
- **Export PNG ou SVG** (vectoriel, un seul tracé), copie dans le presse-papiers.
- **Thème clair et sombre** (Ctrl+T), interface adaptative jusqu'à 900 px de large.

## Aperçu

| Wi-Fi | Contact (vCard) |
|:---:|:---:|
| <img src="docs/screenshots/02-wifi.png" alt="QR code WiFi" width="420"> | <img src="docs/screenshots/03-vcard.png" alt="QR code vCard" width="420"> |
| **Thème sombre** | **Fenêtre étroite** |
| <img src="docs/screenshots/04-dark.png" alt="Thème sombre" width="420"> | <img src="docs/screenshots/05-narrow.png" alt="Fenêtre étroite" width="420"> |

## Télécharger

La [dernière version](https://github.com/WalTho/qr_maker/releases/latest) contient, pour chaque publication :

- **`QR-Maker-…-windows.zip`** : l'application prête à l'emploi. Décompressez le dossier entier, lancez `QR Maker.exe`. Aucune installation, aucune connexion.
- **`qr_maker-…-source.zip`** : le code source.
- **`SHA256SUMS.txt`** : les sommes de contrôle pour vérifier vos téléchargements.

Sur macOS et Linux, lancez l'application depuis le code source (ci-dessous).

## Installation depuis le code source

```bash
git clone https://github.com/WalTho/qr_maker.git
cd qr_maker
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
python main.py
```

## Fonctionnalités

### Types de QR codes

| Type | Exemple de sortie |
|------|-------------------|
| Lien / Texte | `https://example.com` (ou texte libre multi-lignes) |
| Appel | `tel:+33600000000` |
| SMS | `sms:+33600000000?body=Bonjour` |
| E-mail | `mailto:x@y.com?subject=Objet` |
| Contact (vCard) | `BEGIN:VCARD…` (caractères spéciaux échappés) |
| WiFi | `WIFI:T:WPA;S:MonReseau;P:MotDePasse;;` (caractères spéciaux échappés, réseau ouvert géré) |
| Lieu (GPS) | `geo:48.8566,2.3522` |
| Événement (iCal) | `BEGIN:VCALENDAR…` (heure locale, journée entière si seule la date est saisie) |

Les saisies sont validées : un message clair s'affiche (e-mail, numéro, coordonnées, dates,
mot de passe WPA 8-63 caractères…) et le QR code n'est pas généré tant que le contenu est invalide.

### Personnalisation

- Taille (64-1024 px) et marge
- Niveau de correction d'erreur (L / M / Q / H)
- Couleur des modules et du fond, fond transparent (aperçu sur damier)
- Forme des modules : carré, arrondi, rond, espacé, barres horizontales / verticales
- Logo au centre (PNG, JPG, WEBP, BMP, GIF), taille (30 % max) et opacité, par glisser-déposer
  n'importe où sur la fenêtre. Le niveau H est appliqué automatiquement avec un logo.

### Aides à la lisibilité

L'aperçu avertit, sans bloquer : contraste insuffisant ou couleurs inversées, fond transparent,
marge inférieure à 4 modules, taille trop petite pour le contenu, styles en barres (moins tolérants).
Les trois repères carrés restent pleins dans tous les styles.

### Export

- **PNG** (raster) ou **SVG** (vectoriel : un seul tracé, couleurs et style respectés, logo intégré).
- **Ctrl+S** enregistre dans le format courant, **Ctrl+Maj+S** ouvre « Enregistrer sous… ».
- **Ctrl+C** copie l'image (**Ctrl+Maj+C** si un champ texte a une sélection).
- Les fichiers existants ne sont jamais écrasés en mode dossier (suffixe `_1`, `_2`…).

### Dossier de travail surveillé

Le dossier choisi sert à l'export direct **et** est surveillé : tout fichier `.txt` qui y est déposé
est lu (UTF-8 ou Latin-1, 64 Ko max) et remplit automatiquement le formulaire du bon type.

## Tests

```bash
pip install opencv-python-headless numpy      # facultatif : active les tests de décodage
python tests/run_tests.py                     # code de sortie 0 = tout passe
```

Les tests couvrent les constructeurs de contenu, le rendu PNG/SVG, le décodage OpenCV de chaque style,
niveau de correction et taille, le logo, le fond transparent, l'export et les raccourcis clavier
(`QT_QPA_PLATFORM=offscreen` est positionné automatiquement). Un décodage OpenCV n'est pas un scan
sur téléphone : testez toujours avec votre lecteur avant d'imprimer.

## Créer un exécutable (testé : PyInstaller 6.22, Python 3.10, Windows)

Lancer depuis un dossier de build **en dehors** de l'application :

```bash
pip install pyinstaller
mkdir ../_build && cd ../_build
pyinstaller --noconfirm --noconsole --name "QR Maker" --icon ../qr_maker/assets/icon.ico --add-data "../qr_maker/assets;assets" ../qr_maker/main.py
```

Résultat : `dist/QR Maker/QR Maker.exe` (~83 Mo, dossier à distribuer en entier).

## Structure

```
qr_maker/
├── main.py                # Point d'entrée
├── assets/                # Icône, pictogrammes, polices (Figtree, Bricolage Grotesque, licence OFL)
├── ui/                    # Fenêtre, thème (QSS), formulaires, aperçu, personnalisation, dialogues
├── qr_types/              # Formulaires par type de contenu
├── utils/                 # Construction/validation des chaînes, rendu PNG/SVG, surveillance de dossier
├── tests/run_tests.py     # Tests automatiques
└── docs/                  # Notes de conception et de produit, captures d'écran
```

| Paquet | Rôle |
|--------|------|
| `PyQt6` | Interface graphique |
| `qrcode[pil]` | Génération des QR codes |
| `Pillow` | Rendu, couleurs, logo |
| `watchdog` | Surveillance de dossier |

---

<div align="center">

### Ce projet vous est utile ?

Il est gratuit et sans publicité. Si vous voulez soutenir son développement :

[![Buy Me a Coffee](https://img.shields.io/badge/☕%20Offrez%20moi%20un%20caf%C3%A9-b08d57?style=for-the-badge&logoColor=0a110e)](https://buymeacoffee.com/walto)

Fait par [Thomas Flament](https://github.com/WalTho), développeur web full-stack et UI/UX freelance.

</div>
