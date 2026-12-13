# QR Maker — DESIGN (this app only)

## Direction contract
- **THESIS.** "Atelier prune": a friendly workshop table. The QR code sits like a printed card on a deep plum stage, lit
  by a soft spotlight, so the one thing you came to make is always the brightest object. Refuses: grey dark-mode form,
  blue accent, cream-and-terracotta "warm".
- **OWN-WORLD.** Plum (#3A1D4D) stage and selection, marigold (#FFC43D) for the single primary action, warm blush-white
  ground (#FBF6F3), plum-black ink (#2B1836). Rounded 10-14 px controls, 1 px warm hairlines, painted (not stock) controls.
- **STORY.** Pick a type, type content, watch the code draw itself, adjust look, save or copy, get a toast.
- **FIRST VIEWPORT.** Left column: brand, 4x2 icon tiles for content type, form, working-folder chip. Centre: plum stage,
  QR card, info line, warnings, [Enregistrer] (marigold) + [Copier]. Right: 312 px "Personnaliser" panel.
- **FORM.** Three-zone tool (form | stage | inspector); inspector becomes a slide-in drawer under 1100 px.
- **FINISH.** Reviewed by screenshots at 3 sizes + hi-dpi + both dark palettes (`_shots/qr6`); no external finish agent was run (see imperfections).

## Colour (Restrained + one committed field)
Light: ground #FBF6F3, panel #FFFFFF, border #E6D8D6, ink #2B1836, muted #6E5B78, accent/selection #3A1D4D,
sun #FFC43D (text on it #2B1836), stage #3A1D4D (+ glow #55306D), error #A4201A on #FDE9E6, warn #7A4B00 on #FFF0CC.
Dark (replaced 2026-12-13, plum dark removed): TWO selectable palettes in `ui/theme.py` (`VERT`, `GRAPHITE`), no purple.
- **Vert encre** (default dark, same family as the portfolio): ground #0A110F, panel #0F1815, field #141F1B, border #233229,
  ink (bone) #ECE6D8, muted #9AA39B, accent + primary action brass #C9A45C (text on it #0A110F), stage #060A08 (calm, darker than ground).
- **Graphite chaud**: ground #1B1A18, panel #232220, field #2B2A27, border #3B3A36, ink #ECE8E1, muted #A39E95,
  marigold #FFC233 kept as accent, stage #121110.
- Both: white QR card is the brightest thing; shadows/scrim/drawer shadow are neutral black (tokens `shadow`, `scrim`,
  `drawer_shadow`); toast is bone on dark; all text AA (tested in `tests/run_tests.py`, also a "no violet" hue check).
- Choice (QSettings `theme` = light | vert | graphite; legacy "dark" reads as vert): Affichage > Thème (Suivre le système /
  Clair / Sombre vert encre / Sombre graphite). Header button cycles Clair -> Vert encre -> Graphite, tooltip names the current
  theme. First run follows the OS (dark -> Vert encre) until the user chooses. Ctrl+T cycles.
- Kept on purpose: the "Prune" swatch (a QR module colour offered to users) and the hue-wheel gradient in the colour picker.
The QR image itself is never themed: black on white by default, swatches only offer high-contrast pairs.

## Type (bundled, OFL, loaded with QFontDatabase from `assets/fonts`)
- **Figtree** (variable): all UI, 12-15 px, weights 500-700.
- **Bricolage Grotesque** (variable): wordmark, section headings, empty-state title only.
Licences: `assets/fonts/OFL-*.txt`. Hinting disabled so spacing stays even on fractional DPI.

## Components (all in `ui/widgets.py`, painted with QPainter, theme-aware)
TypeSelector (sliding plum pill, arrow keys), Segmented PNG|SVG, SwatchPicker (roving focus, custom colour ring),
DropZone (dashed, drag-over state, thumbnail, click/Enter to browse), Switch (animated), SoftCombo (painted chevron),
Notice (error/warn/hint with icon), Toast (fade + rise, 2.8 s), IconButton (SVG icon follows theme), BrandMark.
Icons: 24 px authored SVG strokes (1.8), rendered through QtSvg in `ui/theme.py`.

## Motion
QR cross-fades and scales 0.965 -> 1 (240 ms ease-out) on each re-render; type pill slides (200 ms); switch and
segmented pill (160-180 ms); toast 260 ms in / 320 ms out; drawer slides 220 ms; empty-state ghost code breathes slowly.
No page-load choreography.

## Responsive
Left column = 30 % of width clamped 340-440. Min window 880x600. Under 1100 px the inspector leaves the layout and opens
from a "Personnaliser" button (Ctrl+P, Esc closes); dropping a logo opens it automatically.

## Accessibility
Every painted control is focusable with a visible ring (keyboard focus only), arrow-key navigation, accessible names,
explicit tab order (`MainWindow._setup_tab_order`). Contrast: muted text 6:1+ on ground, warn/error text >= 5:1.

## Finish pass (2026-12-13)
- **Theme**: QSettings key `theme` (registry; `QR_MAKER_CONFIG=<dir>` forces an .ini for tests). First run follows the OS
  colour scheme and keeps following it live until the user picks one (menu or button); the explicit choice is then stored.
  The app also sets a theme QPalette and forces the Fusion style (via `_UiStyle`), so dialogs, popups and the colour dialog
  match; Qt's own strings are loaded in French when available. Added tokens: `placeholder` (>= 4.5:1), `edge` (field outline, >= 3:1).
- **Wordmark**: Figtree 800. Bricolage's "Q" has a long tail that read as an underline; Bricolage stays for headings only
  (empty-state copy avoids the letter Q for the same reason).
- **ShapePicker** (replaces the module-style combo): 3 x 2 painted tiles previewing each style on a mini code, using the
  current module/background colours; arrows/Home/End, tooltips, accessible name.
- **Password bullets**: root cause was U+25CF (Qt's default bullet) missing from Figtree; the proxy style returns U+2022.
- **Sizes**: smallest text 13 px; slider hit height 28; link buttons 24 + padding; keyboard focus rings use `accent`/`ink`
  (marigold rings failed 3:1 on white). Folder hint hides under 700 px height to give the form room.
- Imperfect (fixed in the last-fix pass below): native file dialogs, toast over Personnaliser, no click-outside drawer.

## Last fix pass (2026-12-13)
- **File dialogs** (`ui/dialogs.py`): Qt non-native QFileDialog styled with the theme (light/dark), themed toolbar icons,
  sidebar (work folder, Home, Desktop, Documents, Pictures, Downloads, drives), PNG/SVG filters (suffix follows filter),
  default dir, overwrite confirmation (also re-checked when the extension is appended).
- **Toast**: bottom-centre of the stage, just above Enregistrer/Copier, never over a primary control (tested at 4 sizes).
- **Drawer**: scrim click, Esc, focus returns to Personnaliser.
- **Short windows** (< 700 px high): compact density (no subtitle/heading, 46 px type tiles, tighter paddings, folder
  status hidden); the form gets ~300 px at 880x600.
- Imperfect: the folder dialog's accept button still reads "Ouvrir" (Qt); toast can touch the QR card edge at 880x600.
