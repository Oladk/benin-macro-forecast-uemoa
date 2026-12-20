// Construit un support de restitution « façon cabinet » à partir d'un fichier de contenu JSON.
// Usage : node build_deck.js contenu.json sortie.pptx
// Les chiffres viennent des tables produites par les scripts d'analyse ; ce fichier ne fait que la mise en page.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./apply_theme.js");

const [, , specPath, outPath] = process.argv;
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));

const THEME = {
  name: "Restitution",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "14213D", lt1: "FFFFFF", dk2: "4A5568", lt2: "F2F4F7",
    accent1: "E8772E", accent2: "1F4E79", accent3: "7A8494", accent4: "C9CED6",
    accent5: "C8323F", accent6: "2A9D8F", hlink: "1F4E79", folHlink: "4A5568",
  },
};
const HEX = THEME.colors;
const ORANGE = HEX.accent1, BLEU = HEX.accent2, GRIS = HEX.accent3, GRIS_CLAIR = HEX.accent4;
const ROUGE = HEX.accent5, VERT = HEX.accent6, AMBRE = "D99A2B", NUIT = HEX.dk1;
// focus = l'objet de l'étude (Bénin) ; neutre = comparaison ; rouge, ambre et vert réservés aux niveaux de risque
const TON = { focus: ORANGE, bleu: BLEU, nuit: NUIT, neutre: GRIS, mauvais: ROUGE, bon: VERT, alerte: AMBRE };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 pouces
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = spec.meta.author;
pres.title = spec.meta.title;
pres.subject = spec.meta.subject || spec.meta.title;
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITRE",
  background: { color: HEX.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.4, w: 8.8, h: 1.6, fontSize: 32, bold: true, color: C.background1, valign: "bottom", align: "left", fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.15, w: 8.8, h: 1.2, fontSize: 16, color: C.background2, valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.5, 0.6, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.25, w: 9.0, h: 0.95, fontSize: 22, bold: true, color: C.text1, valign: "top", align: "left", fontFace: THEME.headFontFace }, text: "" } },
    { text: { text: spec.meta.footer, options: { x: 0.5, y: 5.25, w: 6.5, h: 0.25, fontSize: 9, color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.25, w: 0.5, h: 0.25, fontSize: 9, color: HEX.accent3, align: "right" },
});

function source(slide, texte) {
  if (!texte) return;
  slide.addText(texte, { x: 0.5, y: 4.95, w: 9.0, h: 0.28, fontSize: 9, italic: true, color: C.accent3, margin: 0, isTextBox: true, objectName: "Source" });
}

function puces(items, opts = {}) {
  return items.map((t, i) => {
    const runs = typeof t === "string" ? { text: t } : t;
    const entete = !!runs.bold;
    const paragraphe = !!runs.p;  // petit paragraphe sans puce
    return { text: runs.text, options: { bullet: entete || paragraphe ? false : { indent: 14 }, breakLine: i < items.length - 1, paraSpaceAfter: paragraphe ? 8 : 6, paraSpaceBefore: entete && i > 0 ? 8 : 0, bold: entete, color: runs.tone ? TON[runs.tone] : undefined } };
  });
}

function graphique(slide, g, x, y, w, h) {
  const pct = !!g.pct;
  // Pourcentages à la française : espace insécable avant le signe (« 48 % »).
  // Une décimale : PowerPoint écrirait « 44.8% » selon la langue du poste. Les valeurs sont multipliées par 1 000
  // et le format place une virgule littérale : 448 s'affiche « 44,8 % » partout.
  const virgule = pct && /^0\.0%$/.test(g.format || "");
  const echelle = virgule ? 1000 : 1;
  const fmt = virgule ? "0\\,0\"\u00a0%\"" : pct ? (g.format || "0%").replace(/%$/, "\u00a0%") : (g.format || "#,##0");
  const commun = {
    x, y, w, h,
    catAxisLabelColor: HEX.dk2, valAxisLabelColor: HEX.dk2,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
    catAxisLabelFontSize: 10, valAxisLabelFontSize: 10, dataLabelFontSize: 10, legendFontSize: 10,
    valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLineColor: GRIS_CLAIR, valAxisLineShow: false,
    valAxisLabelFormatCode: fmt, dataLabelFormatCode: fmt, dataLabelColor: HEX.dk1,
    showLegend: g.series.length > 1, legendPos: "t",
  };
  if (g.valMax !== undefined) commun.valAxisMaxVal = g.valMax * echelle;
  if (g.valMin !== undefined) commun.valAxisMinVal = g.valMin * echelle;
  // Valeurs négatives : étiquettes des catégories au bord du graphique, pas sur la ligne du zéro.
  if (g.labelsLow) commun.catAxisLabelPos = "low";
  const data = g.series.map((s) => ({ name: s.name, labels: g.labels, values: s.values.map((v) => (virgule ? Math.round(v * echelle) : v)) }));
  if (g.kind === "line") {
    slide.addChart(pres.charts.LINE, data, {
      ...commun, chartColors: g.series.map((s) => TON[s.tone] || GRIS), lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 7,
      showValue: !!g.showValue, dataLabelPosition: "t", objectName: g.name,
    });
  } else {
    const horiz = g.kind === "barH";
    const couleurs = g.series.length === 1 && g.highlight
      ? g.labels.map((l) => (g.highlight.includes(l) ? TON[g.highlightTone || "focus"] : TON[g.baseTone || "nuit"]))
      : g.series.length === 1 && g.baseTone
      ? g.labels.map(() => TON[g.baseTone])
      : g.series.map((s) => TON[s.tone] || GRIS);
    slide.addChart(pres.charts.BAR, data, {
      ...commun, barDir: horiz ? "bar" : "col", chartColors: couleurs, barGapWidthPct: 60,
      // g.stacked : barres empilées, avec l'axe des valeurs visible et sans étiquette sur chaque morceau
      barGrouping: g.stacked ? "stacked" : "clustered",
      showValue: !g.stacked, dataLabelPosition: g.stacked ? "ctr" : "outEnd", valAxisHidden: !g.stacked, objectName: g.name,
    });
  }
}

const NIVEAU = { "Élevé": ROUGE, "Moyen": AMBRE, "Faible": VERT, "Dépassement": ROUGE, "Vigilance": AMBRE, "Conforme": VERT };

for (const s of spec.slides) {
  if (s.type === "title") {
    const slide = pres.addSlide({ masterName: "TITRE" });
    slide.addText(s.title, { placeholder: "title" });
    slide.addText(s.subtitle, { placeholder: "body" });
    if (s.note) slide.addText(s.note, { x: 0.6, y: 4.7, w: 8.8, h: 0.5, fontSize: 11, color: GRIS_CLAIR, margin: 0, isTextBox: true, objectName: "Mention" });
    continue;
  }
  const slide = pres.addSlide({ masterName: "CONTENU" });
  slide.addText(s.title, { placeholder: "title" });

  if (s.type === "stats") {
    const n = s.stats.length, larg = (9.0 - 0.3 * (n - 1)) / n;
    s.stats.forEach((st, i) => {
      const x = 0.5 + i * (larg + 0.3);
      slide.addShape(pres.shapes.RECTANGLE, { x, y: 1.35, w: larg, h: 2.35, fill: { color: C.background2 }, line: { type: "none" }, objectName: `Carte ${i + 1}` });
      slide.addText(st.value, { x: x + 0.15, y: 1.5, w: larg - 0.3, h: 0.85, fontSize: 34, bold: true, color: TON[st.tone] || C.text1, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
      slide.addText(st.label, { x: x + 0.15, y: 2.4, w: larg - 0.3, h: 1.2, fontSize: 12, color: C.text2, valign: "top", margin: 0, isTextBox: true });
    });
    if (s.takeaway) slide.addText(s.takeaway, { x: 0.5, y: 3.95, w: 9.0, h: 0.9, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "Message" });
  } else if (s.type === "twocol") {
    [s.left, s.right].forEach((col, i) => {
      const x = 0.5 + i * 4.65;
      slide.addShape(pres.shapes.RECTANGLE, { x, y: 1.35, w: 4.35, h: 3.45, fill: { color: C.background2 }, line: { type: "none" } });
      slide.addText(col.heading, { x: x + 0.2, y: 1.45, w: 3.95, h: 0.45, fontSize: 15, bold: true, color: C.text1, margin: 0, isTextBox: true });
      slide.addText(puces(col.bullets), { x: x + 0.2, y: 1.95, w: 3.95, h: 2.75, fontSize: 13, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    });
  } else if (s.type === "process") {
    const n = s.steps.length, larg = (9.0 - 0.25 * (n - 1)) / n;
    s.steps.forEach((st, i) => {
      const x = 0.5 + i * (larg + 0.25);
      // st.focus : étape couverte par un test (pastille orange) ; s.hSize / s.tSize : tailles de police si beaucoup d'étapes
      slide.addShape(pres.shapes.OVAL, { x: x, y: 1.4, w: 0.5, h: 0.5, fill: { color: st.focus ? C.accent1 : C.text1 }, line: { type: "none" } });
      slide.addText(String(i + 1), { x: x, y: 1.4, w: 0.5, h: 0.5, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
      slide.addText(st.h, { x, y: 2.05, w: larg, h: 0.55, fontSize: s.hSize || 14, bold: true, color: C.text1, valign: "top", margin: 0, isTextBox: true });
      slide.addText(st.t, { x, y: 2.6, w: larg, h: 2.2, fontSize: s.tSize || 12, color: C.text2, valign: "top", margin: 0, isTextBox: true });
    });
  } else if (s.type === "chart") {
    graphique(slide, s.chart, 0.4, 1.25, 5.9, 3.6);
    slide.addShape(pres.shapes.RECTANGLE, { x: 6.5, y: 1.35, w: 3.0, h: 3.45, fill: { color: C.background2 }, line: { type: "none" } });
    if (s.heading) slide.addText(s.heading, { x: 6.65, y: 1.45, w: 2.7, h: 0.45, fontSize: 14, bold: true, color: C.text1, margin: 0, isTextBox: true });
    slide.addText(puces(s.bullets), { x: 6.65, y: s.heading ? 1.95 : 1.5, w: 2.7, h: s.heading ? 2.75 : 3.2, fontSize: s.boxSize || 12, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  } else if (s.type === "image") {
    // figure R déjà dessinée (PNG) à gauche, encadré de constats à droite ; s.ratio = hauteur / largeur de l'image
    slide.addImage({ path: s.image, x: 0.4, y: 1.25, w: 5.9, h: 5.9 * s.ratio, objectName: s.name || "Figure", altText: s.alt || s.title });
    slide.addShape(pres.shapes.RECTANGLE, { x: 6.5, y: 1.35, w: 3.0, h: 3.45, fill: { color: C.background2 }, line: { type: "none" } });
    if (s.heading) slide.addText(s.heading, { x: 6.65, y: 1.45, w: 2.7, h: 0.45, fontSize: 14, bold: true, color: C.text1, margin: 0, isTextBox: true });
    slide.addText(puces(s.bullets), { x: 6.65, y: s.heading ? 1.95 : 1.5, w: 2.7, h: s.heading ? 2.75 : 3.2, fontSize: s.boxSize || 12, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  } else if (s.type === "table") {
    const lignes = [s.header.map((h) => ({ text: h, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk1 } } }))];
    s.rows.forEach((r) => lignes.push(r.map((cell, j) => {
      const niveau = NIVEAU[cell];
      if (s.levelCols && s.levelCols.includes(j) && niveau) return { text: cell, options: { bold: true, color: HEX.lt1, fill: { color: niveau }, align: "center" } };
      return { text: String(cell), options: { color: HEX.dk1 } };
    })));
    slide.addTable(lignes, { x: 0.5, y: 1.3, w: 9.0, colW: s.colW, fontSize: s.fontSize || 11, fontFace: THEME.bodyFontFace, border: { type: "solid", pt: 0.5, color: GRIS_CLAIR }, valign: "middle", margin: 0.05, autoPage: false, objectName: "Tableau" });
  } else if (s.type === "bullets") {
    slide.addText(puces(s.bullets), { x: 0.5, y: 1.35, w: 9.0, h: 3.5, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  }
  source(slide, s.source);
  if (s.notes) slide.addNotes(s.notes);
}

(async () => {
  await pres.writeFile({ fileName: outPath });
  await applyTheme(outPath, THEME);
  console.log("Support écrit :", path.resolve(outPath));
})();
