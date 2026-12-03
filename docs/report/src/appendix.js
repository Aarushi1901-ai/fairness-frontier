// Appendices A-K (project record annexures folded into the report).
const { P, EQ, BL, NL, H1, H2, H3, TABLE, FIG } = require("./lib");
const { LIT } = require("./chapters");

function apA() {
  return [
    H1("Appendix A: Literature Triage", false, true, "A"),
    P("**Specification-to-record crosswalk.** Section 15.2 of the specification lists Annexures A–I for the project record. The appendices of this report carry the same letters and the same content, and the separately submitted Project Record reproduces them behind the crosswalk below. Appendices J (AI-use declaration) and K (contribution statement) are additional items required by the course."),
    ...TABLE("Specification annexures and where they are met", ["Spec annexure", "Required content", "In this report / record"], [
      ["A", "Literature triage table, 15 papers, with a 'what is unknown' column", "Appendix A (18 works)"],
      ["B", "Full derivations longhand, plus the SymPy notebook", "Appendix B; docs/annexure_B_sympy_verification.ipynb"],
      ["C", "Datasheets and label-provenance audits for every dataset", "Appendix C"],
      ["D", "Ethics clearance and data-handling declaration", "Appendix D"],
      ["E", "Timestamped Gate 4 pre-registration and AUC-matching tolerance", "Appendix E (commit 3b29bf1)"],
      ["F", "Model cards with tuning budget per model", "Appendix F"],
      ["G", "Complete run registry, exclusions listed with reasons", "Appendix G; full 626-run listing in the Project Record"],
      ["H", "Compute accounting and reduction decisions", "Appendix H"],
      ["I", "Research diary (solo project: one diary)", "Appendix I"],
    ], [1300, 4200, 3526], { size: 20 }),
    P("{T:Literature triage full} is the literature triage table required by the specification (it repeats {T:Literature triage} of Chapter 2, so that this appendix stands alone in the Project Record). It covers eighteen works, each recorded with its key result and *what it leaves unknown*. Papers were found by following the citation trails of the two impossibility papers [@chouldechova2017, @kmr2017] forward, and by searching for the terms \"impossibility theorem\", \"fairness trade-off\", \"equalized odds post-processing\", \"label bias fairness\" and \"folktables\". A paper was kept if it either (a) states or relaxes an impossibility result, (b) proposes an intervention evaluated here, or (c) bears directly on measurement (data, labels, uncertainty)."),
    ...TABLE("Literature triage full: every work, its key result and what it leaves unknown", ["Work", "Key result", "What is unknown"], LIT, [2300, 3600, 3126], { size: 18 }),
  ];
}

function apB(N) {
  return [
    H1("Appendix B: Full Derivations", false, true, "B"),
    H3("B.1 Chouldechova identity"),
    P("**Assumptions, named.** (A1) The decision is binary, so each person falls in exactly one cell of the confusion matrix. (A2) The population is fixed and finite, with *n* people of whom a fraction *p* is positive, 0 < *p* < 1. (A3) At least one person is predicted positive and 0 < PPV < 1, so PPV is defined and the ratio (1 − PPV)/PPV exists. (A4) Nothing is assumed about how the decision is made: it may use group-specific or randomised thresholds, which is why the identity applies to every rule on the frontier."),
    P("Fix one group of size *n* with confusion matrix TP, FP, FN, TN. By definition:"),
    EQ("*p* = (TP + FN)/*n*,   PPV = TP/(TP + FP),   FNR = FN/(TP + FN),   FPR = FP/(FP + TN)."),
    P("Step 1. The number of positives is TP + FN = *np*, so TP = (1 − FNR)·*np*."),
    P("Step 2. From the definition of PPV, FP = TP·(1 − PPV)/PPV = *np*(1 − FNR)(1 − PPV)/PPV."),
    P("Step 3. The number of negatives is FP + TN = *n*(1 − *p*). Dividing Step 2 by it gives"),
    EQ("FPR = [*p*/(1 − *p*)] · [(1 − PPV)/PPV] · (1 − FNR).   ∎"),
    P("**Corollary.** Let groups A and B share PPV ∈ (0, 1) and FNR ∈ [0, 1). Writing *k* = (1 − PPV)(1 − FNR)/PPV > 0,"),
    EQ("FPR_{A} − FPR_{B} = *k* [ *p*_{A}/(1 − *p*_{A}) − *p*_{B}/(1 − *p*_{B}) ] = *k* (*p*_{A} − *p*_{B}) / [(1 − *p*_{A})(1 − *p*_{B})]."),
    P("Since *k* > 0 and the denominator is positive, the difference is zero if and only if *p*_{A} = *p*_{B}. Unequal base rates therefore force unequal FPR when PPV and FNR are equalised. The map *p* ↦ *p*/(1 − *p*) is increasing, so the group with the higher base rate has the higher FPR. This is exactly the COMPAS pattern: Black defendants' re-arrest rate was 0.51, against 0.39 for White defendants."),
    H3("B.2 KMR theorem (exact)"),
    P("**Setting and assumptions.** Two groups *g* ∈ {A, B} with base rates 0 < *p*_{g} < 1; a score *R* taking values in [0, 1]; outcome *Y* ∈ {0, 1}. **Theorem.** A score that is calibrated within both groups and balanced for both classes exists only if (i) *p*_{A} = *p*_{B} or (ii) prediction is perfect."),
    P("**Proof.** Let *R* ∈ [0, 1] be a score, and for group *g* let *x*_{g} = E[*R* | *Y* = 0, *g*] and *y*_{g} = E[*R* | *Y* = 1, *g*]. By the law of total expectation,"),
    EQ("E[*R* | *g*] = (1 − *p*_{g}) *x*_{g} + *p*_{g} *y*_{g}."),
    P("Within-group calibration means E[*Y* | *R* = *r*, *g*] = *r* for all *r*. Taking expectations gives E[*R* | *g*] = E[*Y* | *g*] = *p*_{g} (calibration in the large), so"),
    EQ("(1 − *p*_{g}) *x*_{g} + *p*_{g} *y*_{g} = *p*_{g},   equivalently   *x*_{g}(1 − *p*_{g}) = *p*_{g}(1 − *y*_{g}).        (B.1)"),
    P("Balance for the negative class means *x*_{A} = *x*_{B} =: *x*, and for the positive class *y*_{A} = *y*_{B} =: *y*. Writing (B.1) for both groups and subtracting:"),
    EQ("(*p*_{A} − *p*_{B})(*y* − *x*) − (*p*_{A} − *p*_{B}) = 0   ⇒   (*p*_{A} − *p*_{B})(*y* − *x* − 1) = 0."),
    P("So either *p*_{A} = *p*_{B}, or *y* − *x* = 1. Since *x*, *y* ∈ [0, 1], the latter forces *x* = 0 and *y* = 1. Every negative then has score 0 and every positive score 1, which is perfect prediction. **Both degenerate cases are attainable.** (i) If *p*_{A} = *p*_{B} = *p*, the constant score *R* = *p* is calibrated within each group (E[*Y* | *R* = *p*, *g*] = *p*) and balanced (*x* = *y* = *p* in both groups). (ii) The perfect score *R* = *Y* is calibrated (E[*Y* | *R* = *r*, *g*] = *r* for *r* ∈ {0, 1}) and balanced (*x* = 0, *y* = 1 in both groups). So the theorem is sharp: a calibrated and balanced score exists exactly in these two cases. ∎ The proof uses only calibration in the large, which is weaker than within-group calibration, so the theorem holds under the weaker hypothesis."),
    H3("B.3 Approximate bound"),
    P("Now let |*e*_{g}| ≤ ε where *e*_{g} = E[*R* | *g*] − *p*_{g}, let |*x*_{A} − *x*_{B}| ≤ η and |*y*_{A} − *y*_{B}| ≤ η, and write *s*_{g} = *y*_{g} − *x*_{g} < 1. Rearranging (1 − *p*)*x* + *py* = *p* + *e* gives"),
    EQ("*p*_{g} = (*x*_{g} − *e*_{g}) / (1 − *s*_{g}).        (B.2)"),
    P("Adding and subtracting (*x*_{B} − *e*_{B})/(1 − *s*_{A}):"),
    EQ("*p*_{A} − *p*_{B} = [(*x*_{A} − *e*_{A}) − (*x*_{B} − *e*_{B})]/(1 − *s*_{A}) + *p*_{B}(*s*_{A} − *s*_{B})/(1 − *s*_{A})."),
    P("The first numerator is at most η + 2ε in absolute value, and |*s*_{A} − *s*_{B}| ≤ |*y*_{A} − *y*_{B}| + |*x*_{A} − *x*_{B}| ≤ 2η. Hence"),
    EQ("|*p*_{A} − *p*_{B}| ≤ (η + 2ε + 2η *p*_{B}) / (1 − *s*_{A}).   ∎"),
    P("Exchanging the roles of A and B gives a second valid bound, and the smaller of the two is reported. When ε = η = 0 the bound gives Δ*p* = 0 unless *s*_{A} = 1, which recovers B.2."),
    P(`**Tightness on the data.** {T:Approximate KMR bound} reports ε, η, the bound and the actual base-rate gap for every model in California, and Section 3.5.2 gives the fifty-state picture: the bound held in every state and model, and the actual gap is a fraction of the bound (median ${Number(N.h2.race.kmr_tight_median).toFixed(2)} for race and ${Number(N.h2.sex.kmr_tight_median).toFixed(2)} for sex), because real scores are far from balanced.`),
    H3("B.4 Convexity"),
    P("**Proposition.** For a fixed score and group, the set of (FPR, TPR) pairs attainable by randomised threshold rules is convex. *Proof.* A randomised rule applies rule *r*_{1} with probability λ and rule *r*_{2} with probability 1 − λ. Its expected FPR and TPR are the λ-mixtures of the two rules' values, so the set contains every segment between two of its points. The joint set over two groups is the Cartesian product of two convex sets, and is therefore convex. ∎"),
    P(`**Counterexample (image not convex).** The disparity map sends joint operating points to (|ΔPPV|, |ΔFPR| + |ΔFNR|). PPV = *p*TPR/(*p*TPR + (1 − *p*)FPR) is not linear in (FPR, TPR), so the image of a convex set need not be convex. Take exact binormal ROC curves with AUC = ${N.cx.auc} in both groups, *p*_{A} = ${N.cx.pA}, *p*_{B} = ${N.cx.pB}, and the same admissibility rules as Section 3.3.4. The frontier points P_{1} = (${N.cx.p1}) and P_{2} = (${N.cx.p2}) are both attainable. Their midpoint (${N.cx.m}) lies ${N.cx.gap} *below* the frontier at that |ΔPPV|. No admissible rule reaches or dominates it, so neither the region nor its frontier is convex. The gap was confirmed on a grid four times denser. {F:Non-convexity} shows the chord.`),
    ...FIG("/home/claude/fairness-frontier/figures/fig_convexity.png", "Non-convexity counterexample (exact binormal ROC curves)", 4.2),
    H3("B.5 Machine verification"),
    P("The script *scripts/verify_theory_sympy.py* checks five statements symbolically with SymPy [@sympy]: the identity of B.1, the closed form of its corollary, Equation (B.2), the factorisation (*p*_{A} − *p*_{B})(*y* − *x* − 1) of B.2, and the decomposition used in B.3. All five pass. The unit tests additionally check the identity numerically on 200 random confusion matrices, and the bound of B.3 on 100 random score distributions."),
  ];
}

function apC(N) {
  return [
    H1("Appendix C: Datasheets and Label Provenance", false, true, "C"),
    P("Following the datasheets-for-datasets template [@gebru2021], each dataset is described by what its outcome variable *measures* and what it is *taken to represent*. The two are kept apart throughout."),
    ...TABLE("Datasheet: ACSIncome (folktables), 2018", ["Question", "Answer"], [
      ["Source", "U.S. Census Bureau ACS 2018 1-Year PUMS [@acs2018], extracted with folktables [@ding2021]"],
      ["Population", "Persons over 16 who worked ≥ 1 hour/week in the past year and reported positive income (folktables filter)"],
      ["Size used", `${N.acs_rows} persons in 50 states; 10 features`],
      ["Outcome measured", "Self- or household-reported total person income (PINCP) above $50,000"],
      ["Outcome taken to represent", "Nothing beyond itself. The task is a benchmark, not a decision system. Income above a fixed nominal cut-off is not the same quantity across states with different costs of living"],
      ["Known measurement issues", "Self-report and proxy-report error; top-coding; Census imputation of missing values; the $50,000 cut-off is not inflation- or region-adjusted"],
      ["Group attributes", "RAC1P and SEX as recorded by the survey (administrative categories; respondents choose from fixed lists)"],
      ["Licence and use", "Public-use microdata, released for statistical use. No linkage and no re-identification"],
    ], [2600, 6426], { size: 20 }),
    ...TABLE("Datasheet: COMPAS (ProPublica)", ["Question", "Answer"], [
      ["Source", "ProPublica compas-analysis repository, file cox-parsed.csv [@larson2016]"],
      ["Population", `Broward County, FL, defendants screened in 2013–14; ${N.compas.n_all} after ProPublica's filters, ${N.compas.n} Black or White`],
      ["Outcome measured", "A new arrest within 730 days of screening, recorded in county records"],
      ["Outcome taken to represent", "Re-offending. Arrest depends on policing intensity, which itself differs by neighbourhood and race, so the label is a biased proxy [@fogliato2020]"],
      ["Use in this project", "Reproduction target only (Gate 2). No conclusions are drawn from it"],
      ["Identifiers", "The file contains names. These are dropped on load, never printed, and the raw file is excluded from the repository"],
    ], [2600, 6426], { size: 20 }),
  ];
}

function apD(N) {
  return [
    H1("Appendix D: Ethics Clearance and Data-Handling Declaration", false, true, "D"),
    P(`Ethics clearance for this project was obtained from the School before any dataset was downloaded (clearance date: ${N.ethics_date}). The ACS data were downloaded on 2 December 2026 and the COMPAS data on 30 November 2026.`),
    P("The data-handling conditions of the project specification were followed as stated:"),
    NL("**Clearance before download.** No dataset was obtained before clearance was recorded, even though all data are public.", "ethics"),
    NL("**No re-identification, no linkage.** Neither dataset was joined with any external source, and no attempt was made to identify any person.", "ethics"),
    NL("**No individual-level publication.** The report, slides and repository contain only aggregate statistics. Raw data files are excluded from version control (*.gitignore*). COMPAS identifiers are dropped on load.", "ethics"),
    NL("**No deployment language.** The report does not recommend any decision rule, threshold or system for use.", "ethics"),
    P("Signed: ______________________   (Aarushi Bhargava)          Date: ______________"),
  ];
}

function apE(N) {
  return [
    H1("Appendix E: Pre-registered Analysis Plan", false, true, "E"),
    P(`The plan below was committed to the repository and tagged *gate4-preregistration* (commit ${N.prereg_commit}, ${N.prereg_date}). This was before any ACS data had been downloaded, and therefore before any held-out state was analysed. Deviations after that point are listed in {T:Protocol deviations}.`),
    ...TABLE("Pre-registered settings", ["Setting", "Value"], [
      ["Development state", "CA (largest sample), chosen before any results"],
      ["Group definitions", "race (RAC1P 1 vs 2); sex (SEX 1 vs 2)"],
      ["Splits", "50/20/30, stratified on group × label; train ≤ 30,000, test ≤ 60,000"],
      ["Exclusion rule", "Group B test rows < 300 → excluded and logged"],
      ["AUC target and tolerance", "Lowest full-capacity validation AUC − 0.002; ±0.005 on validation"],
      ["Rule set", "200 deterministic + 200 randomised per group; all pairs"],
      ["Admissibility", "Accuracy within 0.02 of best; ≥ 2 % positives per group"],
      ["Summary statistic", "d∗ (distance to origin); secondary: least error gap at |ΔPPV| ≤ 0.02"],
      ["Bootstrap", "Stratified, paired; 1000 resamples × 5 seeds (dev), 200 × 3 (sweep; raised to 5 seeds by deviation 2)"],
      ["H1 criterion", "Inside only if below the 2.5th percentile of the frontier at own |ΔPPV| and accuracy"],
      ["H2 criterion", "Omitted-structure F-test p < 0.05 rejects \"(Δp, AUC) suffice\""],
      ["H3 criterion", "Paired 95 % CI of Δd∗ vs logistic regression excludes 0"],
      ["H4 criterion", "d∗ shift CI above the spread of d∗ across matched models"],
    ], [3000, 6026], { size: 20 }),
    ...TABLE("Protocol deviations", ["#", "Change", "Reason and effect"], N.deviations, [500, 3800, 4726], { size: 20 }),
  ];
}

function apF(N) {
  return [
    H1("Appendix F: Model Cards", false, true, "F"),
    P("One card per model, following Mitchell et al. [@mitchell2019], summarised in a single table for the development state (CA, race, five seeds). *Tuning budget* is the number of model fits used by AUC matching, as logged per seed. All models are trained on the same 30,000-row training split, tuned on the validation split only, and evaluated on the test split."),
    ...TABLE("Model cards (development state, means over five seeds)", ["Model", "Knob (final values)", "Fits per seed", "Val AUC", "Test AUC", "Intended use / caveat"], N.cards, [1300, 1900, 1100, 900, 900, 2926], { size: 18 }),
    P("**Not intended for:** any real decision about any person. All models exist only to populate the achievable region."),
  ];
}

function apG(N) {
  return [
    H1("Appendix G: Run Registry", false, true, "G"),
    P(`Every run is logged in *results/run_registry.csv* with its time stamp, state, group definition, seed, status and reason. Excluded and failed runs are listed and never deleted. {T:Run registry summary} summarises the ${N.reg.total} registry entries, and {T:Excluded state} lists every exclusion.`),
    ...TABLE("Run registry summary", ["Kind", "Group def.", "OK", "Excluded", "Failed", "Runs with an unmatched model"], N.reg.summary, [1300, 1300, 1000, 1200, 1000, 3226], { size: 20 }),
    ...TABLE("Excluded state × group-definition combinations", ["Group def.", "States excluded (group-B test rows < 300)"], N.reg.excluded, [1600, 7426], { size: 20 }),
  ];
}

function apH(N) {
  return [
    H1("Appendix H: Compute Accounting", false, true, "H"),
    P(`All runs were executed on a 2-vCPU Linux workspace. The ACS download (about 1.5 GB) was run on the student's laptop. Total recorded run time was ${N.core_hours} core-hours. {T:Compute reductions} lists the reduction decisions taken, each documented before the sweep was run.`),
    ...TABLE("Compute reductions", ["Decision", "Full specification", "Used here", "Justification"], [
      ["Training rows per state", "All", "≤ 30,000", "Largest states have > 100k rows; matching needs many fits"],
      ["Test rows per state", "All", "≤ 60,000", "Bootstrap cost scales with test size"],
      ["Bootstrap resamples", "≥ 1000", "1000 (dev), 200 (sweep)", "Sweep d∗ intervals are wide mainly because of seed and sample size, not resample count"],
      ["Seeds per state", "≥ 5", "5 (dev and sweep; 3 at pre-registration, raised by deviation 2); label-noise study 3; second task 1 outside CA", "Seed-to-seed s.d. of d∗ is reported in the atlas"],
      ["Exp. gradient training rows", "All", "≤ 12,000", "Deviation 1; conservative for the method"],
      ["Adversarial debiasing", "All states", "California, 5 seeds × 2 groups", "Deviation 3; PyTorch training is the slowest arm"],
      ["Second task (ACSPublicCoverage)", "All states, ≥ 5 seeds", "CA 3 seeds; other states 1 seed; no interventions outside CA", "Deviation 4; replication only"],
    ], [2200, 1500, 2000, 3326], { size: 20 }),
  ];
}

function apI(N) {
  return [
    H1("Appendix I: Research Diary", false, true, "I"),
    P("This is a solo project. The research diary is kept as a dated project log, reconstructed from the repository history (every commit is time-stamped on GitHub) and from the run registry, so each entry can be checked against the public record."),
    ...TABLE("Project log", ["Date", "Milestone"], N.log, [2200, 6826], { size: 20 }),
  ];
}

function apJ() {
  return [
    H1("Appendix J: AI-Use Declaration", false, true, "J"),
    P("The project specification makes this appendix mandatory. An AI assistant (Claude, Anthropic) was used substantially in this project, in the following ways:"),
    BL("**Code.** The assistant wrote the first version of the *frontier* library, the scripts and the unit tests from the project specification. The student reviewed it, ran it, and is responsible for understanding and defending every line."),
    BL("**Debugging decisions surfaced by the assistant** and checked by the student. Examples: the COMPAS reproduction initially missed by 1.5–2.6 points, because the published table uses ProPublica's *cox-parsed* population and not the two-year file; the reductions arm initially sat inside the frontier, because its base learner was not AUC-matched; and L2 regularisation barely changes logistic-regression AUC, so an L1 knob was needed."),
    BL("**Theory.** The approximate bound (3.3) and the convexity counterexample were derived with the assistant's help. Both were machine-checked (SymPy and an exact-ROC computation) and must be reproduced by the student at the whiteboard without notes."),
    BL("**Writing.** The assistant drafted this report and the presentation from the results files. All numbers in the report are generated from the result files by script, not typed by hand."),
    P("The assistant did not have access to any data beyond what is described in Appendix C, and no data were sent to it beyond aggregate results and the public files listed there."),
  ];
}

function apK() {
  return [
    H1("Appendix K: Contribution Statement", false, true, "K"),
    P("CRediT-style contribution statement for this solo project:"),
    BL("**Aarushi Bhargava:** conceptualisation within the given specification; investigation; data curation (ACS download); validation; formal analysis; writing – review and editing; visualisation review. AI-assisted software and drafting are declared in Appendix J."),
    BL("**Prof. Dr. Rabinder Henry (supervisor):** supervision; project specification; ethics oversight."),
    P("Signed: ______________________          ______________________"),
    P("                (Student)                                    (Supervisor)"),
  ];
}

module.exports = { apA, apB, apC, apD, apE, apF, apG, apH, apI, apJ, apK };
