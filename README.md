# QR Maker — Python / PyQt6

Générateur de QR codes multiformat avec aperçu en direct, interface sombre et export PNG.
Fonctionne hors ligne : aucune requête réseau.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
```

## Lancement

```bash
python main.py
```

## Fonctionnalités

### Types de QR codes
| Type | Exemple de sortie |
|------|-------------------|
| URL / Texte | `https://example.com` (ou texte libre multi-lignes) |
| Téléphone | `tel:+33600000000` |
| SMS | `sms:+33600000000?body=Bonjour` |
| Email | `mailto:x@y.com?subject=Objet` |
| vCard (Contact) | `BEGIN:VCARD…` (caractères spéciaux échappés) |
| WiFi | `WIFI:T:WPA;S:MonReseau;P:MotDePasse;;` (`;` `,` `:` `\` échappés, réseau ouvert « nopass » géré) |
| GPS | `geo:48.8566,2.3522` |
| Événement iCal | `BEGIN:VCALENDAR…` (heure locale, journée entière si seule la date est saisie) |

Les saisies sont validées : un message clair s'affiche sous le sélecteur de type
(email, numéro, coordonnées, dates, mot de passe WPA 8–63 caractères…) et le QR
n'est pas généré tant que le contenu est invalide.

### Personnalisation
- Taille (64–1024 px) et marge
- Niveau de correction d'erreur (L / M / Q / H)
- Couleur des modules et du fond, fond transparent (aperçu sur damier)
- Style des modules : carré, arrondi, cercle, carré espacé, barres horizontales / verticales
- Logo au centre (PNG, JPG, WEBP, BMP, GIF), taille (max 30 %) et opacité ;
  glisser-déposer d'une image n'importe où sur la fenêtre. Le niveau H est
  appliqué automatiquement avec un logo.
- Bouton « Réinitialiser »

### Aides à la lisibilité
L'aperçu signale, sans bloquer : contraste insuffisant ou couleurs inversées,
fond transparent, marge < 4 modules, taille trop petite pour le contenu,
styles en barres (moins robustes), contenu trop long (message d'erreur).

### Export
- **Ctrl+S** : enregistre le PNG (directement dans le dossier de travail s'il est choisi, sinon dialogue)
- **Ctrl+Maj+S** : enregistrer sous… (choix de l'emplacement)
- **Ctrl+C** : copie l'image dans le presse-papiers (Ctrl+Maj+C si le focus est dans un champ texte avec sélection)
- Les fichiers existants ne sont jamais écrasés en mode dossier (suffixe `_1`, `_2`…)
- Export PNG uniquement (pas de SVG)

### Dossier de travail et surveillance
Le dossier choisi dans la colonne de gauche sert à l'export direct **et** est surveillé :
tout fichier `.txt` qui y est déposé (ou renommé en `.txt`) est lu (UTF-8 ou Latin-1,
64 Ko max) et remplit automatiquement le formulaire du bon type.

## Vérification

Les QR générés ont été décodés avec OpenCV (`QRCodeDetectorAruco` / `QRCodeDetector`) :
tous les types, les 6 styles, les 4 niveaux de correction, couleurs, fond transparent,
logo (jusqu'à 30 %), tailles de 64 à 1024 px. Les scripts de test ne sont pas livrés
avec l'application. Un décodage OpenCV n'est pas un scan sur téléphone :
testez toujours avec votre lecteur avant d'imprimer.

## Créer un exécutable (non testé ici)

```bash
pip install pyinstaller
pyinstaller --noconsole --name "QR Maker" --icon assets/icon.ico --add-data "assets;assets" main.py
```
(Sous Linux/macOS, remplacer `;` par `:` dans `--add-data`.)

## Structure

```
qr_maker/
├── main.py                # Point d'entrée
├── requirements.txt
├── assets/                # Icône et pictogrammes du thème
├── ui/
│   ├── main_window.py     # Fenêtre, menus, raccourcis, glisser-déposer
│   ├── theme.py           # Feuille de style sombre (QSS)
│   ├── qr_value_input.py  # Sélecteur de type + formulaires + validation
│   ├── qr_preview.py      # Aperçu, copie, export PNG
│   └── qr_customizer.py   # Panneau de personnalisation
├── qr_types/
│   └── type_widgets.py    # Formulaires par type
└── utils/
    ├── qr_builder.py      # Construction / validation / analyse des chaînes QR
    ├── qr_render.py       # Rendu image (Pillow + qrcode), avertissements
    └── folder_watcher.py  # Surveillance de dossier (watchdog)
```

## Dépendances

| Paquet | Rôle |
|--------|------|
| `PyQt6` | Interface graphique |
| `qrcode[pil]` | Génération QR |
| `Pillow` | Rendu, couleurs, logo |
| `watchdog` | Surveillance de dossier |
