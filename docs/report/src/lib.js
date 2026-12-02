// Formatting helpers for the uGDX report format:
// Times New Roman 12, 1.5 spacing, justified; chapter headings 16 bold,
// sub-headings 14 bold; figures/tables centred with chapter-numbered captions.
const fs = require("fs");
const {
  Paragraph, TextRun, ImageRun, AlignmentType, HeadingLevel, Table, TableRow, TableCell,
  WidthType, BorderStyle, ShadingType, PageBreak, PositionalTab, PositionalTabAlignment,
  PositionalTabRelativeTo, PositionalTabLeader, VerticalAlign,
} = require("docx");

const FONT = "Times New Roman";
const LINE = 360; // 1.5 spacing
const TEXT_W = 9026; // A4 width 11906 - 2*1440 margins

// --- citations: numbered in order of first appearance -------------------
const cite = { order: [], seen: new Map() };
function citeNum(key) {
  if (!cite.seen.has(key)) { cite.order.push(key); cite.seen.set(key, cite.order.length); }
  return cite.seen.get(key);
}

// --- cross-references: {T:caption words} / {F:caption words} resolve to "Table 3.5" /
// "Figure 3.7" using the captions recorded by the previous build pass (index.json).
const PREV = fs.existsSync(__dirname + "/index.json") ? JSON.parse(fs.readFileSync(__dirname + "/index.json", "utf8")) : { figures: [], tables: [] };
const unresolved = [];
function xref(kind, key) {
  const list = kind === "T" ? PREV.tables : PREV.figures;
  const hit = list.find(c => c.includes(key));
  if (!hit) { unresolved.push(kind + ":" + key); return kind === "T" ? "Table ?" : "Figure ?"; }
  return hit.split(":")[0];
}
function resolveRefs(text) { return text.replace(/\{(T|F):([^}]+)\}/g, (_, k, key) => xref(k, key)); }

// --- inline markup: **bold**, *italic*, _{sub}, ^{sup}, [@key] or [@a,@b] citations
function runs(text, base = {}) {
  text = resolveRefs(String(text));
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\}|\[@[^\]]+\])/g;
  let last = 0, m;
  const push = (t, o = {}) => { if (t) out.push(new TextRun({ text: t, font: FONT, size: 24, ...base, ...o })); };
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index));
    const t = m[0];
    if (t.startsWith("**")) push(t.slice(2, -2), { bold: true });
    else if (t.startsWith("_{")) push(t.slice(2, -1), { subScript: true });
    else if (t.startsWith("^{")) push(t.slice(2, -1), { superScript: true });
    else if (t.startsWith("[@")) {
      const nums = t.slice(1, -1).split(",").map(s => citeNum(s.trim().replace(/^@/, "")));
      push("[" + nums.join("], [") + "]");
    } else push(t.slice(1, -1), { italics: true });
    last = m.index + t.length;
  }
  push(text.slice(last));
  return out;
}

const P = (text, opts = {}) => new Paragraph({
  children: runs(text), alignment: opts.align || AlignmentType.JUSTIFIED,
  spacing: { line: LINE, after: opts.after ?? 120, before: opts.before ?? 0 },
  indent: opts.indent, keepNext: opts.keepNext,
});
const C = (text, opts = {}) => P(text, { ...opts, align: AlignmentType.CENTER });
const EQ = (text) => new Paragraph({ children: runs(text, { italics: false }), alignment: AlignmentType.CENTER, spacing: { line: LINE, before: 60, after: 120 } });
const BL = (text) => new Paragraph({ children: runs(text), numbering: { reference: "bullets", level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: LINE, after: 60 } });
const NL = (text, ref = "nums") => new Paragraph({ children: runs(text), numbering: { reference: ref, level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: LINE, after: 60 } });

// --- headings and captions ------------------------------------------------
let chap = 0, fig = 0, tab = 0, chapLabel = "0";
const headings = []; // {level, text} for the manual table of contents
const figures = [], tables = [];
function H1(text, numbered = true, pageBreak = true, letter = null) {
  if (numbered) { chap += 1; fig = 0; tab = 0; chapLabel = String(chap); }
  if (letter) { fig = 0; tab = 0; chapLabel = letter; }
  const label = numbered ? `${chap}. ${text}` : text;
  headings.push({ level: 1, text: label });
  return new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: pageBreak, children: [new TextRun({ text: label, font: FONT, size: 32, bold: true })] });
}
function H2(num, text) {
  const label = `${num} ${text}`;
  headings.push({ level: 2, text: label });
  return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: label, font: FONT, size: 28, bold: true })] });
}
function H3(text) {
  return new Paragraph({ keepNext: true, spacing: { line: LINE, before: 120, after: 60 }, children: [new TextRun({ text, font: FONT, size: 24, bold: true })] });
}

function FIG(path, caption, widthIn = 5.8) {
  fig += 1;
  const label = `Figure ${chapLabel}.${fig}: ${caption}`;
  figures.push(label);
  if (!fs.existsSync(path)) { console.warn("MISSING FIGURE", path);
    return [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: `[missing: ${path}]`, font: FONT, size: 22 })] }),
      new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: label, font: FONT, size: 22, bold: true })] })]; }
  const buf = fs.readFileSync(path);
  const { w, h } = pngSize(buf);
  const W = Math.round(widthIn * 96), H = Math.round(W * h / w);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: W, height: H },
        altText: { title: caption, description: caption, name: `fig${chap}_${fig}` } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200, line: 276 },
      children: [new TextRun({ text: label, font: FONT, size: 22, bold: true })] }),
  ];
}

function pngSize(buf) { return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) }; }

const border = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const borders = { top: border, bottom: border, left: border, right: border };

function TABLE(caption, header, rows, widths, opts = {}) {
  let label = null;
  if (!opts.nocaption) { tab += 1; label = `Table ${chapLabel}.${tab}: ${caption}`; tables.push(label); }
  const total = widths.reduce((a, b) => a + b, 0);
  const fs_ = opts.size || 20;
  const keep = rows.length <= 25;
  const cell = (t, i, head, last) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA },
    shading: head ? { fill: "E7E6E6", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 }, verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ keepNext: keep && !last, alignment: (i === 0 && !opts.centerFirst) ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: runs(String(t), { size: fs_, bold: head || undefined }) })],
  });
  return [
    ...(label ? [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 80, line: 276 },
      children: [new TextRun({ text: label, font: FONT, size: 22, bold: true })] })] : []),
    new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
      rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, i, true, false)) }),
        ...rows.map((r, k) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false, k === rows.length - 1)) }))] }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ];
}

// line with dot leader and right-aligned page number (for TOC / LOF / LOT)
function leader(text, page, indent = 0, bold = false) {
  return new Paragraph({ spacing: { line: 300, after: 40 }, indent: { left: indent, right: 500 },
    tabStops: [{ type: "right", position: TEXT_W, leader: "dot" }],
    children: [new TextRun({ text, font: FONT, size: 24, bold }), new TextRun({ text: "\t" + String(page ?? ""), font: FONT, size: 24, bold })] });
}

const PB = () => new Paragraph({ children: [new PageBreak()] });
const BLANK = (n = 1) => Array.from({ length: n }, () => new Paragraph({ children: [] }));

module.exports = { FONT, LINE, TEXT_W, runs, P, C, EQ, BL, NL, H1, H2, H3, FIG, TABLE, leader, PB, BLANK,
  headings, figures, tables, cite, citeNum, chapNo: () => chap, unresolved };
