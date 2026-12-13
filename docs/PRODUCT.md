# QR Maker — PRODUCT (this app only; unrelated to the portfolio site's root PRODUCT.md)

**What it is.** A small native desktop tool (PyQt6, French UI) that turns a link, phone number, SMS, e-mail, contact card,
Wi-Fi, place or calendar event into a QR code, previews it live and exports PNG or SVG.

**Mode.** Operate: the user is in a task (type something, tweak, save/copy). Scanability and consistency lead.

**Who / scene.** Anyone preparing a code for a flyer, a menu, a guest Wi-Fi card, a business card. Usually a quick,
repeated session at a desk, daylight screen. Light theme is default; dark is a toggle (Ctrl+T).

**Tone (user direction).** Warm and friendly: approachable, human, confident. Not childish, not generic.

**Must keep.** All content types and their validation, the QR rendering engine, PNG/SVG export, Ctrl+C / Ctrl+Maj+C rules,
working-folder watcher, logo drag and drop, the test suite (`python tests/run_tests.py`).

**Success.** The QR code is the hero (highest contrast on screen); every setting is findable in two seconds;
saving/copying gives clear feedback; errors say what is wrong and what to do.
