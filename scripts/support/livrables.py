"""Outils communs aux livrables d'une étude de cas : support PowerPoint et mise en forme des nombres.

Le support suit le thème « Restitution » (build_deck.js, apply_theme.js, dans ce dossier).
La note d'une page est faite par note_simple.py. Les chiffres sont passés par le script de chaque cas,
qui les lit dans ses tableaux.

Prérequis : Node.js et `npm install` dans ce dossier ; PowerPoint (version PDF du support).
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
NAVY, ORANGE, GREY, BLUE = "#14213D", "#E8772E", "#B8BEC6", "#1F4E79"


def pct(x, d=0):
    """0.123 -> '12 %' (espace insécable)."""
    return f"{float(x) * 100:.{d}f}".replace(".", ",") + "\u00a0%"


def num(x, d=0):
    """1234.5 -> '1 235' ou '1 234,5' (espaces insécables)."""
    return f"{float(x):,.{d}f}".replace(",", "\u00a0").replace(".", ",")


def pts(x, d=2):
    """0.0082 -> '0,82 point'."""
    v = f"{abs(float(x)) * 100:.{d}f}".replace(".", ",")
    return v + ("\u00a0point" if abs(float(x)) * 100 < 2 else "\u00a0points")


# ------------------------------------------------------------------ support PowerPoint
def build_deck(spec, pptx_path, spec_name):
    """Écrit le contenu, construit le .pptx avec pptxgenjs, puis sa version PDF avec PowerPoint."""
    pptx_path = Path(pptx_path)
    pptx_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path = HERE / spec_name
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run(["node", str(HERE / "build_deck.js"), str(spec_path), str(pptx_path)], check=True)
    pdf = pptx_path.with_suffix(".pdf")
    ps = (f"$p = New-Object -ComObject PowerPoint.Application; "
          f"$d = $p.Presentations.Open('{pptx_path}', $true, $false, $false); "
          f"$d.SaveAs('{pdf}', 32); $d.Close(); $p.Quit()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    return pdf
