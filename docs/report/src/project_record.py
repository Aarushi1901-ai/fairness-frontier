"""Build the Project Record (spec Section 15.2): cover + annexure map, the report's
Appendices A-K, and the complete run registry (every run, including exclusions).

usage: python project_record.py report.pdf ../../../results/run_registry.csv out.pdf
"""
import sys, io
import pandas as pd
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

report_pdf, registry_csv, out_pdf = sys.argv[1:4]

src = PdfReader(report_pdf)
start = None
for i, p in enumerate(src.pages):
    if "Appendix A:" in (p.extract_text() or "")[:200]:
        start = i
        break
assert start is not None, "Appendix A not found"

ss = getSampleStyleSheet()
H = ParagraphStyle("H", parent=ss["Title"], fontName="Times-Bold", fontSize=18, leading=22)
B = ParagraphStyle("B", parent=ss["BodyText"], fontName="Times-Roman", fontSize=11, leading=14)
S = ParagraphStyle("S", parent=B, fontSize=7, leading=8.5)
SB = ParagraphStyle("SB", parent=S, fontName="Times-Bold")


def grid(data, widths, small=False, repeat=1):
    t = Table(data, colWidths=widths, repeatRows=repeat)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Times-Roman", 7 if small else 10),
        ("FONT", (0, 0), (-1, 0), "Times-Bold", 7 if small else 10),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5 if small else 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5 if small else 3),
    ]))
    return t


story = [
    Paragraph("Project Record", H),
    Paragraph("Specification-to-record annexure crosswalk on this page", ParagraphStyle("st", parent=B, alignment=1, fontSize=10)),
    Paragraph("Fairness Impossibility, Demonstrated: An Empirical Pareto Frontier of the "
              "Calibration&ndash;Error-Rate Trade-off across Fifty U.S. States", ParagraphStyle("T", parent=B, alignment=1, fontSize=12, leading=15)),
    Spacer(1, 10),
    Paragraph("Aarushi Bhargava (App ID 2309593), B.Tech (AI &amp; ML), Semester VII<br/>"
              "Supervisor: Prof. Dr. Rabinder Henry<br/>"
              "Design Project Minor (CPT 401), uGDX School of Technology, ATLAS SkillTech University<br/>"
              "Code and results: github.com/Aarushi1901-ai/fairness-frontier", ParagraphStyle("C", parent=B, alignment=1)),
    Spacer(1, 16),
    Paragraph("This record is submitted alongside the six-page IEEE manuscript, as required by Section 15.2 "
              "of the project specification. It holds what a reviewer needs but the paper cannot carry. "
              "Annexures A&ndash;I below are the corresponding appendices of the project report, reproduced "
              "unchanged; the complete run registry for Annexure G follows at the end.", B),
    Spacer(1, 6),
    Paragraph("<b>Solo authorship.</b> This is an approved solo project. Where the specification refers to \"both students\" "
              "or \"research diaries of both students\", it applies to the single student: one research diary (Annexure I), "
              "one student in the CRediT statement (K), and individual accountability for every derivation, script and result.", B),
    Spacer(1, 6),
    Paragraph("<b>HMDA scope note.</b> The specification lists HMDA mortgage data for large-N confirmation. HMDA was not used. "
              "Large-N confirmation comes from two fifty-state ACS tasks: ACSIncome (1,655,429 records) and the full "
              "ACSPublicCoverage replication (1,123,374 records), alongside the COMPAS reproduction. This is logged as deviation 5 (Annexure E).", B),
    Spacer(1, 10),
]
amap = [
    ["Annexure", "Content required by the specification", "Where"],
    ["A", "Literature triage table, 15+ papers, with the \"what is unknown\" column", "Appendix A"],
    ["B", "Full derivations longhand, plus the SymPy verification notebook", "Appendix B; docs/annexure_B_sympy_verification.ipynb"],
    ["C", "Datasheets and label-provenance audits for every dataset", "Appendix C"],
    ["D", "Ethics clearance and the data-handling declaration", "Appendix D"],
    ["E", "Timestamped pre-registration of the analysis plan and AUC-matching tolerance", "Appendix E; git commit 3b29bf1"],
    ["F", "Model cards for every model in the zoo, with tuning budget", "Appendix F"],
    ["G", "Complete run registry, including every excluded run and the reason", "Appendix G + full registry at the end of this record"],
    ["H", "Compute accounting and documented reduction decisions", "Appendix H"],
    ["I", "Research diary (solo project: one diary)", "Appendix I"],
    ["(J)", "AI-use declaration (mandatory)", "Appendix J"],
    ["(K)", "CRediT contribution statement", "Appendix K"],
]
story.append(grid([[Paragraph(c, B) for c in r] for r in amap], [2 * cm, 9 * cm, 6 * cm]))

reg = pd.read_csv(registry_csv)
reg = reg.sort_values(["kind", "state", "group_def", "seed", "noise"], kind="stable")
cols = ["kind", "state", "group_def", "seed", "noise", "status", "reason", "n_test_A", "n_test_B", "n_matched", "seconds"]
head = ["Kind", "State", "Group", "Seed", "Noise", "Status", "Reason", "n test A", "n test B", "Matched", "Sec."]


def fmt(v):
    if pd.isna(v):
        return ""
    if isinstance(v, float):
        return f"{v:.0f}" if v == int(v) else f"{v:.2f}"
    return str(v)


rows = [head] + [[Paragraph(fmt(r[c]), S) for c in cols] for _, r in reg.iterrows()]
counts = reg.groupby(["kind", "status"]).size().unstack(fill_value=0)
summary = ", ".join(f"{k}: {int(r.get('ok', 0))} ok, {int(r.get('excluded', 0))} excluded"
                    + (f", {int(r.get('failed', 0))} failed" if r.get('failed', 0) else "") for k, r in counts.iterrows())

reg_story = [
    Paragraph("Annexure G (continued): complete run registry", ParagraphStyle("H2", parent=H, fontSize=14, alignment=0)),
    Paragraph(f"All {len(reg)} runs, as written by the pipeline to results/run_registry.csv. Excluded runs are listed, "
              f"never deleted. {summary}. Kinds: dev = California development runs; sweep = fifty-state ACSIncome sweep; "
              "noise = label-noise study; adv = adversarial-debiasing arm; covdev/cov = ACSPublicCoverage replication.", B),
    Spacer(1, 6),
    grid(rows, [1.3 * cm, 1.0 * cm, 1.1 * cm, 0.9 * cm, 1.0 * cm, 1.4 * cm, 4.6 * cm, 1.4 * cm, 1.4 * cm, 1.3 * cm, 1.2 * cm], small=True),
]


def render(st):
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                      title="Project Record", author="Aarushi Bhargava").build(st)
    buf.seek(0)
    return PdfReader(buf)


w = PdfWriter()
for p in render(story).pages:
    w.add_page(p)
for p in src.pages[start:]:
    w.add_page(p)
for p in render(reg_story).pages:
    w.add_page(p)
w.add_metadata({"/Title": "Project Record - P40 Fairness Frontier", "/Author": "Aarushi Bhargava"})
with open(out_pdf, "wb") as f:
    w.write(f)
print("pages", len(w.pages), "appendix pages", len(src.pages) - start, "registry rows", len(reg))
