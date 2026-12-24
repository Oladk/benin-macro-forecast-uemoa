"""Note d'une page pour un lecteur qui découvre l'étude.

Ordre fixe : titre qui donne la réponse, qui et quoi, la question, la réponse, un graphique,
ce que montrent les chiffres, ce que je recommande, ce qu'il faut garder en tête, sources.
Les chiffres sont passés par le script de l'étude, qui les lit dans ses tableaux.
"""
import base64
import io
import re
import shutil
import subprocess
import time
from html import escape
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.text import Text

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
NAVY, BLUE, CLAIR, ROUGE = "#14213D", "#1F4E79", "#A9C1DA", "#C0392B"
SIGNATURE = "Étude personnelle de Ronald Oladé Dossou-Kohi, ingénieur statisticien économiste. Décembre 2026. "
ESPACES = ((" :", "\u00a0:"), (" ;", "\u00a0;"), (" ?", "\u00a0?"), (" %", "\u00a0%"), (" $", "\u00a0$"), ("« ", "«\u00a0"), (" »", "\u00a0»"))

CSS = f"""
@page {{ size: A4; margin: 12mm 16mm 10mm 16mm; }}
body {{ font-family: Calibri, 'Segoe UI', sans-serif; font-size: 11pt; color: #1F2733; line-height: 1.3; margin: 0; }}
h1 {{ font-family: Cambria, Georgia, serif; font-size: 18pt; color: {NAVY}; margin: 0 0 5px 0; line-height: 1.15; }}
.qui {{ font-size: 9.5pt; color: #4A5568; border-bottom: 3px solid {NAVY}; padding-bottom: 6px; }}
h2 {{ font-family: Cambria, Georgia, serif; font-size: 12.5pt; color: {BLUE}; margin: 9px 0 2px 0; }}
p {{ margin: 0; }}
.rep {{ background: #F2F4F7; border-left: 4px solid {BLUE}; padding: 6px 11px 7px 11px; margin-top: 9px; }}
.rep h2 {{ margin-top: 0; }}
.gt {{ font-weight: bold; color: {NAVY}; margin: 9px 0 1px 0; }}
img {{ width: 100%; display: block; }}
ol, ul {{ margin: 0; padding-left: 19px; }}
li {{ margin-bottom: 3px; }}
.src {{ font-size: 9pt; color: #4A5568; border-top: 1px solid #B8BEC6; margin-top: 8px; padding-top: 4px; }}
"""


def nb(x):
    """Espaces insécables et apostrophes de la typographie française, dans les textes et les listes."""
    if isinstance(x, str):
        for a, b in ESPACES:
            x = x.replace(a, b)
        return re.sub(r"(?<=\d) (?=\d{3})", "\u00a0", x).replace("'", "\u2019")
    return [nb(v) for v in x]


def image(fig):
    """Graphique matplotlib en PNG base64, avec la police de la note."""
    for ax in fig.axes:
        noms = [t.get_text().replace("'", "\u2019") for t in ax.get_yticklabels()]
        if any(noms):
            ax.set_yticks(ax.get_yticks(), noms)
    for t in fig.findobj(Text):
        t.set_fontfamily("Calibri")
        t.set_fontsize(t.get_fontsize() * 1.12)
        t.set_text(t.get_text().replace("'", "\u2019"))
    fig.tight_layout(pad=0.3)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=220)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def barres(noms, valeurs, textes, couleurs=BLUE, hauteur=1.8, repere=None):
    """Barres horizontales, de haut en bas, avec la valeur écrite au bout. repere : (valeur, texte) d'une limite."""
    fig, ax = plt.subplots(figsize=(7.4, hauteur))
    y = range(len(noms))
    ax.barh(y, valeurs, color=couleurs, height=0.66)
    grand = max(valeurs)
    for i, (v, t) in enumerate(zip(valeurs, textes)):
        ax.text(v + grand * 0.012, i, nb(t), va="center", fontsize=10, color=NAVY,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6})
    if repere:
        ax.axvline(repere[0], color="#666666", lw=1, ls="--")
        ax.text(repere[0], -0.62, nb(repere[1]), ha="center", va="bottom", fontsize=9.5, color="#555555")
    ax.set_yticks(list(y), [nb(n) for n in noms], fontsize=10)
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.set_xlim(0, grand * 1.14)
    ax.set_ylim(len(noms) - 0.5, -0.5)
    for c in ("top", "right", "bottom"):
        ax.spines[c].set_visible(False)
    fig.tight_layout(pad=0.3)
    return image(fig)


def build_note(pdf_path, *, titre, qui, question, reponse, graphique_titre, graphique, constats, recommandations, reserves, sources):
    """constats et recommandations : listes de (titre, texte). reserves : liste de phrases. graphique : PNG en base64."""
    pdf_path = Path(pdf_path)
    titre, qui, question, reponse, graphique_titre, constats, recommandations, reserves, sources = (
        nb(x) for x in (titre, qui, question, reponse, graphique_titre, constats, recommandations, reserves, sources))
    points = lambda rows: "".join(f"<li><b>{t}</b> {x}</li>" for t, x in rows)
    html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>{escape(titre)}</title><style>{CSS}</style></head><body>
<h1>{titre}</h1><div class="qui">{qui}</div>
<h2>La question</h2><p>{question}</p>
<div class="rep"><h2>La réponse</h2><p>{reponse}</p></div>
<p class="gt">{graphique_titre}</p><img src="data:image/png;base64,{graphique}">
<h2>Ce que montrent les chiffres</h2><ol>{points(constats)}</ol>
<h2>Ce que je recommande</h2><ol>{points(recommandations)}</ol>
<h2>Ce qu’il faut garder en tête</h2><ul>{"".join(f"<li>{r}</li>" for r in reserves)}</ul>
<div class="src">{sources}</div></body></html>"""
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
