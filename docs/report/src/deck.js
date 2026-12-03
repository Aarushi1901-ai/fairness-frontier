// End-term presentation. White background, black text, plain academic style:
// no colour bars, no accent lines, no icon circles. Figures are the report's own.
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const N = JSON.parse(fs.readFileSync("/home/claude/report/numbers_full.json", "utf8"));
const S = JSON.parse(fs.readFileSync("/home/claude/report/slide_text.json", "utf8")); // results wording
const FIG = "/home/claude/fairness-frontier/figures/";

const THEME = { name: "P40 Plain", headFontFace: "Arial", bodyFontFace: "Arial",
  colors: { dk1: "000000", lt1: "FFFFFF", dk2: "262626", lt2: "F2F2F2", accent1: "404040", accent2: "7F7F7F",
    accent3: "A6A6A6", accent4: "595959", accent5: "BFBFBF", accent6: "262626", hlink: "000000", folHlink: "404040" } };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.author = "Aarushi Bhargava";
pres.title = "Fairness impossibility, demonstrated";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const FOOT = "Aarushi Bhargava  |  P40 Design Project Minor  |  ATLAS SkillTech University";
const foot = [{ text: { text: FOOT, options: { x: 0.5, y: 5.25, w: 7.5, h: 0.25, fontSize: 9, color: C.accent1 } } }];

pres.defineSlideMaster({ title: "TITLE", background: { color: "FFFFFF" }, objects: [],
  margin: [0.5, 0.5, 0.5, 0.5] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" }, objects: [...foot],
  slideNumber: { x: 9.0, y: 5.22, w: 0.5, h: 0.3, fontSize: 9, color: C.accent1, align: "right" },
  margin: [0.5, 0.5, 0.5, 0.5] });

let n = 0;
function slide(title, notes, section) {
  if (section) pres.addSection({ title: section });
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section ? section : curSection });
  if (section) curSection = section;
  n += 1;
  s.addText(title, { x: 0.5, y: 0.3, w: 9, h: 0.6, fontSize: 26, bold: true, color: C.text1, isTextBox: true, margin: 0, valign: "top", objectName: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
let curSection = "Opening";

function bullets(s, items, box = {}) {
  const arr = items.map((it, i) => {
    const sub = typeof it === "object" && it.sub;
    const text = typeof it === "object" ? it.t : it;
    return { text, options: { bullet: sub ? { indent: 18 } : { indent: 14 }, indentLevel: sub ? 1 : 0,
      fontSize: sub ? 14 : (box.fontSize || 16), color: C.text1, breakLine: i < items.length - 1, paraSpaceAfter: 6 } };
  });
  s.addText(arr, { x: box.x ?? 0.5, y: box.y ?? 1.05, w: box.w ?? 9, h: box.h ?? 4.0, valign: "top", isTextBox: true, margin: 0,
    objectName: box.name || "body" });
}

function img(s, file, x, y, w, alt) {
  if (!fs.existsSync(FIG + file)) { console.warn("MISSING", file); s.addText("[figure pending]", { x, y, w, h: 3, isTextBox: true }); return 3; }
  const buf = fs.readFileSync(FIG + file);
  const W = buf.readUInt32BE(16), H = buf.readUInt32BE(20);
  const h = w * H / W;
  s.addImage({ path: FIG + file, x, y, w, h, altText: alt, objectName: file.replace(".png", "") });
  return h;
}

function table(s, header, rows, opts) {
  const cell = (t, head) => ({ text: String(t), options: { bold: !!head, fontSize: opts.fontSize || 12, color: C.text1,
    fill: head ? { color: "EDEDED" } : undefined, border: { type: "solid", pt: 0.75, color: "000000" }, valign: "middle", margin: 0.04 } });
  s.addTable([header.map(h => cell(h, true)), ...rows.map(r => r.map(c => cell(c)))],
    { x: opts.x, y: opts.y, w: opts.w, colW: opts.colW, autoPage: false, objectName: opts.name || "table" });
}

// ---------------------------------------------------------------- slides
(function title() {
  pres.addSection({ title: "Opening" });
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Opening" });
  s.addImage({ path: "/home/claude/report/logo-000.png", x: 0.5, y: 0.4, w: 2.4, h: 0.745, altText: "ATLAS SkillTech University, uGDX School of Technology", objectName: "logo" });
  s.addText("Fairness Impossibility, Demonstrated", { x: 0.5, y: 1.55, w: 9, h: 0.7, fontSize: 32, bold: true, color: C.text1, isTextBox: true, margin: 0, objectName: "title" });
  s.addText("An empirical Pareto frontier of the calibration / error-rate trade-off across fifty U.S. states",
    { x: 0.5, y: 2.25, w: 9, h: 0.7, fontSize: 18, color: C.text1, isTextBox: true, margin: 0, objectName: "subtitle" });
  s.addText([
    { text: "Aarushi Bhargava", options: { bold: true, breakLine: true } },
    { text: "App ID 2309593  ·  B.Tech (AI & ML), Final Year, Semester VII", options: { breakLine: true } },
    { text: "Solo project  ·  Supervisor: Prof. Dr. Rabinder Henry", options: { breakLine: true } },
    { text: "Design Project Minor (CPT 401)  ·  End-term demonstration  ·  December 2026" },
  ], { x: 0.5, y: 3.4, w: 9, h: 1.4, fontSize: 14, color: C.text1, isTextBox: true, margin: 0, valign: "top", objectName: "byline" });
  s.addNotes("Introduce yourself and the title. One line: the impossibility theorems are usually cited as a premise; this project measures the trade-off they describe, with uncertainty, in fifty states.");
})();

(function () {
  const s = slide("The theorems are cited, rarely measured", S.n_problem, "Problem");
  bullets(s, [
    "A risk score cannot, in general, be both calibrated within groups and give every group equal error rates",
    { t: "Chouldechova (2017): with unequal base rates, equal PPV and equal FNR force unequal FPR", sub: true },
    { t: "Kleinberg, Mullainathan, Raghavan (2017): calibration + balance only if base rates are equal or prediction is perfect", sub: true },
    "Both are exact statements about a boundary that no real system sits on",
    "What a practitioner faces is a region of achievable trade-offs with a lower-left edge: the frontier",
    "This project builds that frontier on real data, with error bars, in 50 states, and tests what moves it",
  ], { h: 3.9 });
})();

(function () {
  const s = slide("Two disparities, one decision rule", S.n_axes);
  bullets(s, [
    "Groups A and B, base rates pA and pB, any decision rule (group thresholds allowed, randomisation allowed)",
    "x = |PPV_A − PPV_B|      predictive-parity (calibration) gap",
    "y = |FPR_A − FPR_B| + |FNR_A − FNR_B|      error-rate gap (0 ⇔ equalised odds)",
    "Achievable region: every (x, y) some admissible rule reaches",
    { t: "admissible: accuracy within 2 points of the best rule, at least 2 % positives per group", sub: true },
    "Frontier: lower-left edge of that region; d* = its distance from the origin",
    { t: "d* = 0 would mean all criteria can hold at once", sub: true },
  ], { w: 9 });
})();

(function () {
  const s = slide("Four pre-registered hypotheses", S.n_hyp);
  table(s, ["", "Hypothesis", "Test"], [
    ["H1", "No model or fairness method lies inside the frontier", "Below the 2.5th bootstrap percentile at its own |ΔPPV| and accuracy"],
    ["H2", "The frontier's position is set by Δp and AUC alone", "WLS of d* on Δp, AUC; F-test for added terms"],
    ["H3", "Fairness methods move systems along the frontier, not the frontier", "Paired bootstrap Δd* vs logistic regression"],
    ["H4", "Label bias moves the frontier more than modelling does", "Inject under-recording; compare with model spread"],
  ], { x: 0.5, y: 1.1, w: 9, colW: [0.6, 4.2, 4.2], fontSize: 13 });
  s.addText("Committed to git (commit 3b29bf1, tag gate4-preregistration) before the ACS data was downloaded.", { x: 0.5, y: 4.35, w: 9, h: 0.4, fontSize: 13, italic: true, color: C.text1, isTextBox: true, margin: 0 });
})();

(function () {
  const s = slide("Theory 1: Chouldechova's identity", S.n_chould, "Theory");
  s.addText("FPR = [ p / (1 − p) ] · [ (1 − PPV) / PPV ] · (1 − FNR)", { x: 0.5, y: 1.1, w: 9, h: 0.6, fontSize: 22, color: C.text1, align: "center", isTextBox: true, margin: 0, fontFace: "Cambria Math" });
  bullets(s, [
    "Derivation: TP = (1 − FNR)·np,  FP = TP·(1 − PPV)/PPV,  divide by negatives n(1 − p)",
    "Same PPV and FNR in both groups ⇒ FPR_A − FPR_B = k · (pA − pB) / [(1 − pA)(1 − pB)],  k > 0",
    "So unequal base rates force unequal FPR; the higher-base-rate group gets the higher FPR",
    `COMPAS: re-arrest rate ${N.compas.p_black} (Black) vs ${N.compas.p_white} (White); identity holds exactly on both confusion matrices`,
  ], { y: 1.95, h: 3.0 });
})();

(function () {
  const s = slide("Theory 2: KMR, and an approximate bound", S.n_kmr);
  bullets(s, [
    "x_g, y_g = mean score among negatives, positives of group g",
    "Calibration in the large: (1 − p)·x + p·y = p   (one line per group, all through (0, 1))",
    "Balance: same x, y for both groups ⇒ (pA − pB)(y − x − 1) = 0 ⇒ equal base rates or perfect prediction",
    { t: "both degenerate cases attainable: s = p if base rates are equal; s = Y if prediction is perfect", sub: true },
    { t: "only calibration-in-the-large is needed, weaker than KMR's assumption", sub: true },
    "Approximate version derived here, for ε-calibrated, η-balanced scores with separation s = y − x:",
  ], { y: 1.05, h: 2.6 });
  s.addText("|pA − pB|  ≤  (η + 2ε + 2η·pB) / (1 − sA)", { x: 0.5, y: 3.65, w: 9, h: 0.5, fontSize: 22, color: C.text1, align: "center", isTextBox: true, margin: 0, fontFace: "Cambria Math" });
  s.addText("Full proofs in Appendix B, reconstructible at the whiteboard; all five steps machine-checked with SymPy.", { x: 0.5, y: 4.4, w: 9, h: 0.4, fontSize: 13, italic: true, color: C.text1, isTextBox: true, margin: 0 });
})();

(function () {
  const s = slide("Theory 3: the frontier is not always convex", S.n_convex);
  img(s, "fig_convexity.png", 5.3, 1.0, 4.2, "Chord between two frontier points dipping below the frontier");
  bullets(s, [
    "Per group, randomised rules reach the whole region under the ROC hull: convex (proof by mixing)",
    "But PPV = p·TPR / (p·TPR + (1 − p)·FPR) is not linear",
    `Exact counterexample (binormal, AUC ${N.cx.auc}, p = ${N.cx.pA} vs ${N.cx.pB}): midpoint of two attainable points lies ${N.cx.gap} below the frontier`,
    "So 'mix two fair-ish policies' does not always give a policy in between",
  ], { w: 4.6, h: 3.9 });
})();

(function () {
  const s = slide("Data and design", S.n_data, "Method");
  table(s, ["", "ACSIncome (folktables)", "COMPAS (ProPublica)"], [
    ["Role", "Main task: all conclusions", "Reproduction target only (Gate 2)"],
    ["Records", `${N.acs_rows} persons, 50 states`, `${N.compas.n} Black or White defendants`],
    ["Outcome", "Income > $50,000 (self-reported)", "Re-arrest within 2 years (proxy for re-offending)"],
    ["Groups", "race: White vs Black alone;  sex: male vs female", "Black vs White"],
    ["Why", "50 natural base-rate gaps Δp = independent variable", "Published FPR / FNR to match"],
    ["Replication", "ACSPublicCoverage: 1,123,374 persons, 50 states", "—"],
  ], { x: 0.5, y: 1.1, w: 9, colW: [1.1, 4.2, 3.7], fontSize: 12 });
  s.addText(`States whose Black test group has fewer than 300 people are excluded and logged (${N.n_excluded_race_income} states for race); sex covers all 50. HMDA, listed in the spec, was not used (deviation 5).`,
    { x: 0.5, y: 4.3, w: 9, h: 0.5, fontSize: 13, color: C.text1, isTextBox: true, margin: 0 });
})();

(function () {
  const s = slide("Pipeline", S.n_pipeline);
  const steps = ["Split\n50/20/30\nstratified", "Fit 5 models;\nmatch AUC\n±0.005 (val)", "All rule pairs:\n200 thresholds +\n200 randomised", "Admissible set\n→ Pareto\nfrontier", "Paired\nbootstrap:\nband, tests", "Binormal\nprediction\nfrom (Δp, AUC)"];
  const w = 1.35, gap = 0.18, y = 1.35, h = 1.2;
  steps.forEach((t, i) => {
    const x = 0.5 + i * (w + gap);
    s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: "FFFFFF" }, line: { color: "000000", width: 1 }, objectName: `step${i + 1}` });
    s.addText(t, { x, y, w, h, fontSize: 12, color: C.text1, align: "center", valign: "middle", isTextBox: true, margin: 0.05 });
    if (i < steps.length - 1) s.addShape(pres.ShapeType.line, { x: x + w, y: y + h / 2, w: gap, h: 0, line: { color: "000000", width: 1, endArrowType: "triangle" }, objectName: `arrow${i + 1}` });
  });
  bullets(s, [
    "Repeated for every state × group definition × seed (5 seeds per state)",
    "Test data never touched while matching AUC; thresholds traced on test only",
    "Every run, including exclusions, written to a run registry",
  ], { y: 2.9, h: 1.8, fontSize: 15 });
})();

(function () {
  const s = slide("Why AUC matching matters", S.n_auc);
  table(s, ["Model", "Group A AUC", "Group B AUC", "ECE A", "ECE B"], N.dev.race.models.map(r => [r[0], r[1], r[2], r[3], r[4]]),
    { x: 0.5, y: 1.1, w: 5.6, colW: [2.2, 0.9, 0.9, 0.8, 0.8], fontSize: 11 });
  bullets(s, [
    "The frontier moves with AUC, so a less accurate method can look 'fairer' for free",
    `All five models bisected on validation AUC to ${N.dev.race.target} ± 0.005`,
    "Caught in development: the reductions method first appeared inside the frontier only because its base model was stronger than the zoo",
  ], { x: 6.4, w: 3.1, h: 3.9, fontSize: 14 });
})();

(function () {
  const s = slide("Gate 2: COMPAS reproduced exactly", S.n_compas, "Results");
  img(s, "fig_compas_reproduction.png", 0.5, 1.05, 6.0, "ProPublica figures vs reproduction, and COMPAS frontier");
  bullets(s, [
    "First attempt missed by 1.5–2.6 points",
    "Cause: the published table uses ProPublica's cox-parsed population, not the two-year file",
    "Re-implemented their filter: 44.85 / 23.45 / 27.99 / 47.72 %, an exact match",
    `The ≥ Medium cut-off sits above the COMPAS frontier`,
    "Caveat: re-arrest is a biased proxy for re-offending; COMPAS is a pipeline check only",
  ], { x: 6.7, w: 2.8, h: 3.9, fontSize: 13 });
})();

function figSlide(title, notes, file, alt, items, section) {
  const s = slide(title, notes, section);
  img(s, file, 0.5, 1.0, 5.4, alt);
  bullets(s, items, { x: 6.15, w: 3.35, h: 4.0, fontSize: 13 });
  return s;
}
figSlide("Result 1: the frontier in California (race)", S.n_frontier, "fig_frontier_dev_race.png", "Achievable region and frontier with band", S.b_frontier);
figSlide("Result 2: nothing gets inside (H1, H3)", S.n_models, "fig_models_vs_frontier_race.png", "Models and interventions vs frontier", S.b_models);
(function () {
  const s = slide("Same AUC, different calibration", S.n_rel);
  img(s, "fig_reliability_race.png", 0.5, 1.05, 9.0, "Reliability diagrams per model and group, California race");
  bullets(s, S.b_rel, { y: 3.35, h: 1.6, fontSize: 14 });
})();
figSlide("Result 3: fifty-state atlas", S.n_atlas, "fig_atlas_sex.png", "d* against base-rate gap across states", S.b_atlas);
figSlide("Result 4: predicted vs measured (H2)", S.n_pred, "fig_pred_vs_measured.png", "Predicted vs measured d* with residuals", S.b_pred);
figSlide("Result 5: label bias vs modelling (H4)", S.n_noise, "fig_label_noise.png", "d* as group-B positives are under-recorded", S.b_noise);

figSlide("Replication: a second task", S.n_cov, "fig_atlas_coverage.png", "ACSPublicCoverage atlas", S.b_cov);

(function () {
  const s = slide("How tight is the approximate bound?", S.n_bound);
  table(s, ["Model", "ε", "η", "Bound on Δp", "Actual Δp", "Actual / bound"], N.dev.race.kmr.map(r => r.slice(0, 6)),
    { x: 0.5, y: 1.1, w: 9, colW: [2.6, 1.0, 1.0, 1.5, 1.4, 1.5], fontSize: 12 });
  bullets(s, S.b_bound, { y: 3.55, h: 1.4, fontSize: 14 });
})();

(function () {
  const s = slide("Verdicts", S.n_verdict, "Conclusion");
  table(s, ["", "Hypothesis", "Verdict", "Evidence"], S.verdicts, { x: 0.5, y: 1.1, w: 9, colW: [0.6, 3.3, 1.4, 3.7], fontSize: 12 });
})();

(function () {
  const s = slide("Societal impact and SDG alignment", S.n_sdg);
  table(s, ["SDG", "Contribution", "Indicator measured"], [
    ["10.3 Reduced inequalities", "Minimum unavoidable racial disparity in 50 states", "d* per state, 95 % CI"],
    ["5.1 Gender equality", "Same for the sex comparison", "d* per state (sex)"],
    ["16.6 / 16.b Accountable institutions", "Open, reproducible test of fairness claims", "Inside-the-frontier test (H1)"],
    ["3.8 Health coverage", "Replication on public health coverage", "d* per state, second task"],
  ], { x: 0.5, y: 1.1, w: 9, colW: [2.5, 3.8, 2.7], fontSize: 13 });
  s.addText("Evidence for accountability, not a deployment recommendation.", { x: 0.5, y: 3.6, w: 9, h: 0.4, fontSize: 14, italic: true, color: C.text1, isTextBox: true, margin: 0 });
})();

(function () {
  const s = slide("Limitations", S.n_limits);
  bullets(s, S.b_limits, { h: 4.0, fontSize: 15 });
})();

(function () {
  const s = slide("Contribution and next steps", S.n_close);
  bullets(s, S.b_close, { h: 2.9, fontSize: 15 });
  s.addText([{ text: "Code, results and figures: ", options: { bold: true } }, { text: S.repo }],
    { x: 0.5, y: 4.2, w: 9, h: 0.4, fontSize: 13, color: C.text1, isTextBox: true, margin: 0, objectName: "repo" });
  s.addText("Live demo next: make compas  →  one dev run  →  regenerate the headline figure", { x: 0.5, y: 4.6, w: 9, h: 0.4, fontSize: 13, italic: true, color: C.text1, isTextBox: true, margin: 0 });
})();

pres.writeFile({ fileName: "/home/claude/report/P40_Final_PPT.pptx" }).then(async f => {
  await applyTheme("/home/claude/report/P40_Final_PPT.pptx", THEME);
  console.log("written", f, n + 1, "slides");
});
