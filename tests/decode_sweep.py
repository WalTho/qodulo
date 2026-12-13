#!/usr/bin/env python3
"""Balayage de décodage en deux temps (le venv principal n'a pas OpenCV) :
  1) python tests/decode_sweep.py render <dossier>     (venv de l'appli : écrit des PNG)
  2) <venv avec opencv> tests/decode_sweep.py decode <dossier>   (relit et compare)
Les noms de fichiers encodent le contenu attendu dans expected.json."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
mode, folder = sys.argv[1], sys.argv[2]
os.makedirs(folder, exist_ok=True)
if mode == "render":
    from utils import qr_render as R
    contents = ["https://example.com/a/path?x=1&y=2", "WIFI:T:WPA;S:Maison;P:motdepasse123;;", "hello",
                "BEGIN:VCARD\nVERSION:3.0\nN:Dupont;Jean\nFN:Jean Dupont\nEND:VCARD"]
    exp = {}
    for style in R.STYLES:
        for ec in "MH":
            for i, value in enumerate(contents):
                name = f"{style}_{ec}_{i}.png"
                R.render_qr(dict(value=value, size=500, marginSize=4, errorCorrectionLevel=ec, moduleStyle=style,
                                 fgColor="#2B1836", bgColor="#FFF4C2")).image.save(os.path.join(folder, name))
                exp[name] = value
    json.dump(exp, open(os.path.join(folder, "expected.json"), "w", encoding="utf-8"))
    print("rendered", len(exp))
else:
    import cv2
    exp = json.load(open(os.path.join(folder, "expected.json"), encoding="utf-8"))
    bad = []
    for name, value in exp.items():
        a = cv2.imread(os.path.join(folder, name))
        a = cv2.copyMakeBorder(a, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        got = ""
        for det in (cv2.QRCodeDetectorAruco, cv2.QRCodeDetector):
            got, _, _ = det().detectAndDecode(a)
            if got:
                break
        if got != value:
            bad.append(name)
    print(f"DECODE SWEEP: {len(exp) - len(bad)}/{len(exp)} OK", ("FAILED: " + ", ".join(bad)) if bad else "")
    sys.exit(1 if bad else 0)
