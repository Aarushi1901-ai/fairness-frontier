// Title page, certificate, acknowledgement, abstract.
const fs = require("fs");
const { Paragraph, TextRun, ImageRun, AlignmentType, TabStopType } = require("docx");
const { FONT, P, C, BLANK } = require("./lib");

const META = {
  title: "Fairness Impossibility, Demonstrated: An Empirical Pareto Frontier of the Calibration–Error-Rate Trade-off across Fifty U.S. States",
  student: "Aarushi Bhargava", appId: "2309593",
  guide: "Prof. Dr. Rabinder Henry", affiliation: "ATLAS SkillTech University",
  course: "Design Project Minor (CPT 401)", klass: "Final Year B. Tech (Semester VII)",
  programme: "B.Tech (Artificial Intelligence & Machine Learning)", ay: "AY: 2026-2027",
};

const t = (text, o = {}) => new TextRun({ text, font: FONT, size: o.size || 24, bold: o.bold, italics: o.italics });
const center = (children, after = 120, before = 0) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 360, after, before }, children });

function logo() {
  const buf = fs.readFileSync(__dirname + "/logo-000.png");
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new ImageRun({ type: "png", data: buf, transformation: { width: 300, height: 93 },
    altText: { title: "ATLAS SkillTech University, uGDX School of Technology", description: "University logo", name: "logo" } })] });
}

function titlePage() {
  return [
    logo(),
    center([t("uGDX School of Technology", { bold: true, size: 28 })], 360),
    center([t("Project Report on")], 240),
    center([t(`“${META.title}”`, { bold: true, size: 28 })], 360),
    center([t("Submitted in partial fulfillment of the requirements")], 0),
    center([t("for the course")], 360),
    center([t(`Course: ${META.course}`, { bold: true })], 0),
    center([t(`Class: ${META.klass}`, { bold: true })], 360),
    center([t("By")], 240),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 360, after: 360 },
      children: [t(META.student), t("          "), t(`App ID: ${META.appId}`)] }),
    center([t("Supervisor:")], 0),
    center([t(META.guide)], 0),
    center([t(`(${META.affiliation})`)], 600),
    center([t(META.ay)], 0),
  ];
}

function certificatePage() {
  return [
    new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 160 },
      children: [new ImageRun({ type: "png", data: fs.readFileSync(__dirname + "/logo-000.png"), transformation: { width: 300, height: 93 },
        altText: { title: "Logo", description: "University logo", name: "logo2" } })] }),
    center([t("uGDX School of Technology", { bold: true, size: 28 })], 480),
    center([t("CERTIFICATE", { bold: true, size: 28 })], 480),
    new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 240 },
      children: [t("This is to certify that the project entitled “"), t(META.title, { bold: true }), t("” is a bonafide work of")] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 360, after: 240 },
      children: [t(META.student, { bold: true }), t("          "), t(`App ID: ${META.appId}`, { bold: true })] }),
    new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 1600 },
      children: [t("submitted in partial fulfilment of the requirement for the course “"), t("Design Project Minor", { bold: true }),
        t("” of Final Year of Bachelor degree in Technology (CS, AI & ML) during academic year 2026-27.")] }),
    new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: 9026 }], spacing: { line: 360 },
      children: [t("Supervisor/Guide"), t("\tExaminer")] }),
    new Paragraph({ spacing: { line: 360 }, children: [t(`(${META.guide})`)] }),
  ];
}

function acknowledgement() {
  return [
    new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 360 },
      children: [t("ACKNOWLEDGEMENT", { bold: true, size: 32 })] }),
    P(`I am grateful to my supervisor, ${META.guide}, for guiding this project and for insisting that every claim in it be backed by a measured quantity. I thank the uGDX School of Technology, ATLAS SkillTech University, for the course structure, the ethics review, and the computing facilities.`),
    P("I also acknowledge the people behind the public resources this work depends on. The U.S. Census Bureau publishes the American Community Survey microdata. The folktables authors packaged it for machine-learning research. ProPublica released the COMPAS data and analysis code that made an exact reproduction possible. The maintainers of scikit-learn, LightGBM, Fairlearn and SymPy wrote the software used here."),
    P("The use of an AI assistant in this project is declared in full in Appendix J."),
    ...BLANK(2),
    new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { line: 360 }, children: [t(META.student)] }),
    new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { line: 360 }, children: [t(`App ID: ${META.appId}`)] }),
  ];
}

module.exports = { META, titlePage, certificatePage, acknowledgement };
