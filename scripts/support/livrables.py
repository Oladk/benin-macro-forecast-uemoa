"""Outils communs aux livrables d'une étude de cas : support PowerPoint et note d'une page en PDF.

Le support suit le thème « Restitution » (build_deck.js, apply_theme.js, dans ce dossier).
La note suit le format d'une note de cabinet : À, De, Objet, en bref, constats, recommandations,
base et limites. Les chiffres sont passés par le script de chaque cas, qui les lit dans ses tableaux.

Prérequis : Node.js et `npm install` dans ce dossier ; PowerPoint (version PDF du support) ;
Microsoft Edge (impression PDF de la note).
"""
import base64
import io
import json
import shutil
import subprocess
import time
from html import escape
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


# ------------------------------------------------------------------ note d'une page
def chart_png(fig):
    """Figure matplotlib -> image PNG en base64, pour l'insérer dans la note."""
    import matplotlib.pyplot as plt
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=220)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


CSS = f"""
@page {{ size: A4; margin: 15mm 17mm 13mm 17mm; }}
body {{ font-family: Calibri, 'Segoe UI', sans-serif; font-size: 10.5pt; color: #1F2733; line-height: 1.35; margin: 0; }}
.top {{ border-bottom: 3px solid {NAVY}; padding-bottom: 6px; display: flex; justify-content: space-between; align-items: flex-end; }}
.kind {{ font-family: Cambria, Georgia, serif; font-size: 20pt; font-weight: bold; color: {NAVY}; letter-spacing: 1px; }}
.meta {{ font-size: 8.5pt; color: #4A5568; text-align: right; }}
table.head {{ font-size: 9pt; margin: 8px 0 10px 0; border-collapse: collapse; }}
table.head td {{ padding: 1px 10px 1px 0; vertical-align: top; }}
table.head td.k {{ color: #4A5568; width: 52px; }}
h2 {{ font-family: Cambria, Georgia, serif; font-size: 11.5pt; color: {NAVY}; margin: 14px 0 5px 0; text-transform: uppercase; letter-spacing: .5px; }}
.bl {{ background: #F2F4F7; border-left: 4px solid {BLUE}; padding: 8px 11px; font-size: 11pt; }}
.row {{ display: flex; gap: 14px; }}
.row .txt {{ flex: 1.15; }}
.row .fig {{ flex: 1; font-size: 8pt; color: #4A5568; }}
.fig img {{ width: 100%; }}
ol {{ margin: 2px 0 0 0; padding-left: 18px; }}
li {{ margin-bottom: 6px; }}
.foot {{ font-size: 8pt; color: #4A5568; border-top: 1px solid {GREY}; margin-top: 16px; padding-top: 6px; }}
b.o {{ color: #C0392B; }}
"""


def build_memo(pdf_path, *, title, topic, date, to, sender, subject, bottom_line,
               findings, chart, chart_caption, recommendations, base_and_limits):
    """Note d'une page. Les textes peuvent contenir du HTML simple (<b>, <b class="o">).

    findings et recommendations : listes de (titre, texte).
    """
    pdf_path = Path(pdf_path)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    items = lambda rows: "".join(f"<li><b>{t}</b> {x}</li>" for t, x in rows)
    html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<title>{escape(title)}</title><style>{CSS}</style></head><body>
<div class="top"><div class="kind">Note</div><div class="meta">{topic}<br>{date}</div></div>
<table class="head">
<tr><td class="k">À</td><td>{to}</td></tr>
<tr><td class="k">De</td><td>{sender}</td></tr>
<tr><td class="k">Objet</td><td>{subject}</td></tr>
</table>
<div class="bl"><b>En bref.</b> {bottom_line}</div>
<h2>Constats</h2>
<div class="row"><div class="txt"><ol>{items(findings)}</ol></div>
<div class="fig"><img src="data:image/png;base64,{chart}"><br>{chart_caption}</div></div>
<h2>Recommandations</h2>
<ol>{items(recommendations)}</ol>
<div class="foot"><b>Base et limites.</b> {base_and_limits}</div>
</body></html>"""
    work = pdf_path.parent / "_note_tmp"
    work.mkdir(exist_ok=True)
    page = work / "note.html"
    page.write_text(html, encoding="utf-8")
    if pdf_path.exists():
        pdf_path.unlink()
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={work / 'profil'}", f"--print-to-pdf={pdf_path}", page.as_uri()],
                   check=True, capture_output=True, timeout=120)
    # Edge rend la main avant d'avoir écrit le fichier : on attend qu'il apparaisse.
    for _ in range(60):
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            break
        time.sleep(1)
    time.sleep(2)
    shutil.rmtree(work, ignore_errors=True)
    if not pdf_path.exists():
        raise SystemExit("La note PDF n'a pas été produite par Edge.")
    return pdf_path
