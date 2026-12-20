"""Nettoie le classeur écrit par R (paquet openxlsx) : retire des relations vers des fichiers de dessin qui n'existent pas.

Excel les ignore, mais d'autres lecteurs (openpyxl, pandas) refusent d'ouvrir le fichier. Aucune donnée n'est touchée.
"""
import re
import shutil
import zipfile
from pathlib import Path

XLSX = Path(__file__).resolve().parents[1] / "livrables" / "Benin_previsions_macro.xlsx"
tmp = XLSX.with_suffix(".tmp")
with zipfile.ZipFile(XLSX) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    names = set(zin.namelist())
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename.startswith("xl/worksheets/_rels/"):
            xml = data.decode("utf-8")

            def garde(m):
                cible = m.group(1)
                chemin = "xl/" + cible.replace("../", "")
                return m.group(0) if chemin in names else ""

            xml = re.sub(r'<Relationship [^>]*Target="([^"]+)"[^>]*/>', garde, xml)
            data = xml.encode("utf-8")
        zout.writestr(item, data)
shutil.move(tmp, XLSX)
print("Classeur nettoyé :", XLSX.name)
