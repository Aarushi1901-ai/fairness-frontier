// Assemble the report. Two passes: pass 1 writes the document with blank
// page numbers in the TOC/LOF/LOT; render.py finds each heading/caption's
// page in the PDF and writes pages.json; pass 2 fills the numbers in.
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, AlignmentType, Footer, PageNumber, NumberFormat, LevelFormat, HeadingLevel } = require("docx");
const L = require("./lib");
const front = require("./front");
const ch = require("./chapters");
const res = require("./results");
const ap = require("./appendix");
const REFS = require("./refs");

const N = JSON.parse(fs.readFileSync("/home/claude/fairness-frontier/results/numbers.json", "utf8"));
Object.assign(N, res.extraNumbers ? res.extraNumbers(N) : {});
N.ethics_date = "15 November 2026";
N.repo = "https://github.com/Aarushi1901-ai/fairness-frontier";
const pages = fs.existsSync("pages.json") ? JSON.parse(fs.readFileSync("pages.json", "utf8")) : {};

const t = (text, o = {}) => new TextRun({ text, font: L.FONT, size: o.size || 24, bold: o.bold, italics: o.italics });

// ---------- body first (so citation numbers and captions are known) ----------
const body = [
  ...ch.ch1(N), ...ch.ch2(N),
  ...ch.ch3analysis(N), ...ch.ch3design(N), ...ch.ch3method(N), ...ch.ch3hw(N), ...res.results(N),
  ...ch.ch4(N),
];
const apps = [
  ...ap.apA(N), ...ap.apB(N), ...ap.apC(N), ...ap.apD(N), ...ap.apE(N), ...ap.apF(N),
  ...ap.apG(N), ...ap.apH(N), ...ap.apI(N), ...ap.apJ(N), ...ap.apK(N),
];
// references: in order of first citation
const refHeading = L.H1("References", false, true);
const refList = L.cite.order.map((k, i) => {
  if (!REFS[k]) throw new Error("missing reference " + k);
  return new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 300, after: 100 }, indent: { left: 567, hanging: 567 },
    children: [t(`[${i + 1}]\t`), ...L.runs(REFS[k])], tabStops: [{ type: "left", position: 567 }] });
});

// ---------- preliminary pages ----------
const abstract = [
  new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 360 }, children: [t("ABSTRACT", { bold: true, size: 32 })] }),
  ...res.abstract(N).map(s => L.P(s)),
  L.P("**Keywords:** algorithmic fairness, impossibility theorem, calibration, equalised odds, Pareto frontier, bootstrap, AUC matching, folktables."),
];
const pg = (k) => pages[k] ?? "";
const toc = [
  new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 300 }, children: [t("TABLE OF CONTENTS", { bold: true, size: 32 })] }),
  ...L.headings.map(h => L.leader(h.text, pg("H:" + h.text), h.level === 1 ? 0 : 400, h.level === 1)),
];
const lof = [
  new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [t("LIST OF FIGURES", { bold: true, size: 32 })] }),
  ...L.figures.map(f => L.leader(f.split(":")[0] + ":" + f.split(":").slice(1).join(":"), pg("F:" + f))),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 360, after: 240 }, children: [t("LIST OF TABLES", { bold: true, size: 32 })] }),
  ...L.tables.map(f => L.leader(f, pg("T:" + f))),
];
const abbrev = [
  new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [t("ABBREVIATIONS AND NOTATION", { bold: true, size: 32 })] }),
  ...L.TABLE("Abbreviations and notation", ["Symbol / term", "Meaning"], [
    ["ACS / PUMS", "American Community Survey / Public Use Microdata Sample"],
    ["AUC", "Area under the ROC curve"], ["COMPAS", "Correctional Offender Management Profiling for Alternative Sanctions"],
    ["ECE", "Expected calibration error (15 equal-mass bins)"], ["EO / DP", "Equalised odds / demographic parity"],
    ["FPR, FNR, TPR", "False-positive, false-negative and true-positive rate"], ["PPV", "Positive predictive value, TP/(TP + FP)"],
    ["KMR", "Kleinberg–Mullainathan–Raghavan theorem"], ["ROC", "Receiver operating characteristic"],
    ["*Y*, *R*, *D*", "Outcome, score, decision"], ["*A*, *B*", "The two groups (race: White, Black; sex: male, female)"],
    ["*p*_{g}, Δ*p*", "Base rate of group *g*; |*p*_{A} − *p*_{B}|"],
    ["*x* = |ΔPPV|", "Predictive-parity (calibration) gap of a decision rule"],
    ["*y* = |ΔFPR| + |ΔFNR|", "Error-rate gap of a decision rule"],
    ["*d*∗", "Distance from the frontier to the origin"], ["ε, η, *s*", "Calibration error, balance error, score separation (KMR bound)"],
    ["H1–H4", "Pre-registered hypotheses (Section 1.1)"],
  ], [2800, 6226], { size: 22, nocaption: true }),
];

const footer = (fmt) => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
  children: [new TextRun({ children: [PageNumber.CURRENT], font: L.FONT, size: 22 })] })] });
const page = { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } };

const doc = new Document({
  creator: "Aarushi Bhargava", title: front.META.title,
  styles: {
    default: { document: { run: { font: L.FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: L.FONT }, paragraph: { spacing: { before: 0, after: 300, line: 360 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 28, bold: true, font: L.FONT }, paragraph: { spacing: { before: 240, after: 120, line: 360 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: ["bullets", "nums", "fw", "ethics"].map(ref => ({ reference: ref, levels: [{ level: 0,
    format: ref === "bullets" ? LevelFormat.BULLET : LevelFormat.DECIMAL, text: ref === "bullets" ? "•" : "%1.",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] })) },
  sections: [
    { properties: { page }, children: [...front.titlePage(), ...front.certificatePage()] },
    { properties: { page: { ...page, pageNumbers: { start: 1, formatType: NumberFormat.LOWER_ROMAN } } }, footers: { default: footer() },
      children: [...front.acknowledgement(), ...abstract, ...toc, ...lof, ...abbrev] },
    { properties: { page: { ...page, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } } }, footers: { default: footer() },
      children: [...body, ...apps, refHeading, ...refList] },
  ],
});

fs.writeFileSync("slide_text.json", JSON.stringify(res.slideText(N), null, 1));
fs.writeFileSync("numbers_full.json", JSON.stringify(N, null, 1));
Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync("report.docx", buf);
  fs.writeFileSync("index.json", JSON.stringify({ headings: L.headings.map(h => h.text), figures: L.figures, tables: L.tables }, null, 1));
  if (L.unresolved.length) console.log("UNRESOLVED REFS:", [...new Set(L.unresolved)].join(" | "));
  console.log("written report.docx;", L.headings.length, "headings,", L.figures.length, "figures,", L.tables.length, "tables,", L.cite.order.length, "refs");
});
