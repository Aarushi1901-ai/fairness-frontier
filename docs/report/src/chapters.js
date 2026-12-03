// Chapters 1, 2, 3.1-3.4 and 4.
const { P, EQ, BL, NL, H1, H2, H3, FIG, TABLE } = require("./lib");
const F = "/home/claude/fairness-frontier/figures/";

function ch1(N) {
  return [
    H1("Introduction"),
    P("Every fairness audit of a risk score eventually meets the same obstacle. A score can be calibrated within each group, so that a predicted 70 % means 70 % for everyone. It can instead give every group the same false-positive and false-negative rates. It cannot, in general, do both. The two classic results that say so are Chouldechova's identity [@chouldechova2017] and the theorem of Kleinberg, Mullainathan and Raghavan (KMR) [@kmr2017]. Both appeared in 2016–17, after ProPublica's analysis of the COMPAS recidivism tool [@angwin2016] started a public argument about which notion of fairness that tool violated."),
    P("Since then the two theorems have been cited thousands of times, but almost always as a premise: \"fairness criteria conflict, therefore we must choose\". Far less often has anyone measured *how much* they conflict on a real task. The theorems are exact statements about the boundary case. They say that perfect calibration and perfect error-rate balance cannot hold together unless base rates are equal or prediction is perfect. Real systems are never at that boundary. What a practitioner actually faces is a *region* of achievable trade-offs, with a lower-left edge (a Pareto frontier) whose position depends on how different the groups' base rates are and how good the predictor is. This project builds that frontier and measures it."),
    H2("1.1", "Problem Definition"),
    P("Consider a binary outcome *Y*, a score *R*, a decision *D* derived from the score, and two groups *A* and *B* with base rates *p*_{A} = P(*Y* = 1 | *A*) and *p*_{B}. For any decision rule, which may use group-specific thresholds and may randomise, we record two disparities:"),
    BL("the **predictive-parity gap** *x* = |PPV_{A} − PPV_{B}|, a decision-level form of the calibration requirement; and"),
    BL("the **error-rate gap** *y* = |FPR_{A} − FPR_{B}| + |FNR_{A} − FNR_{B}|, which is zero exactly when equalised odds holds."),
    P("The set of (*x*, *y*) pairs reachable by some admissible rule is the **achievable region**, and its lower-left boundary is the **frontier**. The problem is to construct this frontier empirically, with honest uncertainty, on a real prediction task. The task is the folktables **ACSIncome** problem [@ding2021], predicting whether a person's income exceeds $50,000 from 2018 American Community Survey data. It is constructed in every one of the fifty U.S. states, because the states supply fifty naturally occurring base-rate gaps Δ*p*. The construction must answer four questions the theorems themselves cannot:"),
    NL("Is any trained model or fairness method actually *inside* the frontier (H1)?"),
    NL("Is the frontier's position determined by Δ*p* and AUC alone (H2)?"),
    NL("Do fairness-aware methods move the frontier, or only move a system along it (H3)?"),
    NL("Does label measurement bias move it more than modelling choices do (H4)?"),
    H2("1.2", "Aims and Objectives"),
    P("The aim is to replace a cited theorem with a measured object. The objectives, each with a concrete piece of evidence, are:"),
    ...TABLE("Objectives and evidence of completion", ["#", "Objective", "Evidence in this report"], [
      ["O1", "Ethics clearance; datasheet and label-provenance audit for each dataset", "Appendices C and D"],
      ["O2", "Derive the Chouldechova identity and the KMR theorem in full; machine-check them", "Section 3.3.1, Appendix B, SymPy script"],
      ["O3", "Derive an approximate-impossibility bound and test its tightness on real data", "Section 3.3.1, {T:Approximate KMR bound}"],
      ["O4", "Reproduce ProPublica's published COMPAS disparities (blocking gate)", "Section 3.5.1, exact match"],
      ["O5", "Build an AUC-matched model zoo and trace the frontier with bootstrap bands", "Sections 3.3.3–3.3.5, {F:California (race), with bootstrap}"],
      ["O6", "Construct the frontier in all fifty states for two group definitions", "Section 3.5.4, {F:against base-rate gap, race}"],
      ["O7", "Test the frontier predicted from (Δp, AUC) alone against the measured one", "Section 3.5.5, {F:binormal prediction from}"],
      ["O8", "Measure the effect of fairness interventions and of label noise on the frontier", "Sections 3.5.3 and 3.5.6"],
    ], [700, 5000, 3326], { size: 20 }),
    H2("1.3", "Scope of the Project"),
    P("The project is an empirical-theoretical study, not a product. Its scope is:"),
    BL("**Tasks:** ACSIncome (2018, 1-Year person survey), all fifty states, as the primary task. ACSPublicCoverage is a replication task (Section 3.5.7). COMPAS appears only as a reproduction target. It is never used to draw conclusions."),
    BL("**Groups:** two binary group definitions. *Race* compares respondents recorded as White alone (RAC1P = 1) with Black or African American alone (RAC1P = 2). *Sex* compares male and female (SEX = 1, 2). Both are administrative survey categories, and their limitations are discussed in Section 3.5.8."),
    BL("**Models:** five score models matched to a common AUC, plus three fairness interventions (pre-, in- and post-processing)."),
    BL("**HMDA (scope note):** the specification also lists HMDA mortgage data for large-*N* confirmation. HMDA was not used. Large-*N* confirmation comes instead from two fifty-state ACS tasks: ACSIncome (1,655,429 records) and the full ACSPublicCoverage replication (1,123,374 records), about 2.8 million records together, alongside the COMPAS reproduction. The substitution is logged as deviation 5 in Appendix E."),
    BL("**Authorship:** this is an approved solo project by Aarushi Bhargava (App ID 2309593). Where the specification speaks of \"both students\" or \"research diaries of both students\", it applies here to the single student: one research diary (Appendix I), one student in the CRediT statement (Appendix K), and individual accountability for every derivation, script and result."),
    BL("**Out of scope:** intersectional or multi-group partitions, distribution shift over time, and any recommendation about deploying a system. The study measures trade-offs. It does not say which point on the frontier anyone should choose."),
    H2("1.4", "Existing System"),
    P("There is no existing system in the product sense. The current practice this project replaces has three typical forms. Most commonly, the impossibility results are cited and the analysis stops there. Second, a single model is trained, a table of group metrics is produced, and the metrics are observed to conflict. This is the failure mode the project specification warns against [@spec]. Third, fairness methods are compared by their metric values without controlling for their predictive power. Because the frontier itself moves with AUC, an un-matched comparison cannot tell whether a method moved the frontier or merely traded accuracy for fairness. Toolkits such as Fairlearn [@fairlearn] and AIF360 implement interventions and metrics but do not construct the achievable region. Recent work has begun to map relaxed versions of the trade-off [@bell2023, @hsu2022]. A fifty-state atlas with bootstrap bands, AUC matching and a test against a closed-form prediction does not yet exist."),
    H2("1.5", "Societal Impact and SDG Alignment"),
    P("Risk scores now shape decisions about loans, hiring, health care and bail. When such a score treats groups differently, the people affected need to know whether the difference could have been avoided or whether it is the unavoidable price of a base-rate gap. This project produces that evidence as a measured quantity. It gives regulators, auditors and the public a reference for how much disparity a fair-minded designer *cannot* remove on a real task. It also gives the size of the gains from better prediction and from better outcome measurement, so that effort can go where it actually moves the trade-off. The project makes no deployment recommendation (ethics condition 12). Its impact is evidence for accountability, not a product."),
    P("{T:Sustainable Development} maps the work to the United Nations Sustainable Development Goals [@un2015], each with an indicator this project measures."),
    ...TABLE("Alignment with the Sustainable Development Goals", ["SDG and target", "How the project contributes", "Measured indicator in this report"], [
      ["SDG 10 Reduced Inequalities, target 10.3 (equal opportunity, eliminate discriminatory practices)", "Quantifies the minimum unequal treatment by race that any income-based decision rule must accept, and what reduces it", "d* per state (race), 95 % CI; exchange rate per AUC point"],
      ["SDG 5 Gender Equality, target 5.1 (end discrimination against women)", "Same construction for the sex comparison in all 50 states", "d* per state (sex); share of states where the frontier is away from fairness"],
      ["SDG 16 Peace, Justice and Strong Institutions, targets 16.6 (accountable institutions) and 16.b (non-discriminatory policies)", "Gives auditors a reproducible, open test of whether a fairness claim is achievable; reproduces the COMPAS audit exactly", "Whether a system's operating point lies inside the frontier (H1); COMPAS reproduction error"],
      ["SDG 3 Good Health and Well-being, target 3.8 (health coverage)", "Replication on public health-insurance coverage (ACSPublicCoverage)", "d* per state for the coverage task"],
    ], [2600, 3600, 2826], { size: 19 }),
  ];
}

const LIT = [
    ["Chouldechova (2017) [@chouldechova2017]", "Identity linking FPR, FNR, PPV and base rate; with unequal base rates, equal PPV and equal FNR force unequal FPR.", "How large the forced gap is on a realistic task, and how it varies with Δp."],
    ["Kleinberg, Mullainathan, Raghavan (2017) [@kmr2017]", "Calibration within groups plus balance for both classes is possible only with equal base rates or perfect prediction; an approximate version exists.", "How tight the approximate version is on real data."],
    ["Angwin et al.; Larson et al. (2016) [@angwin2016, @larson2016]", "COMPAS: Black defendants had a much higher FPR and lower FNR than White defendants at the ≥ Medium cut-off.", "Whether any threshold policy could have done better at equal accuracy."],
    ["Hardt, Price, Srebro (2016) [@hardt2016]", "Equalised odds achievable by post-processing with group-specific, possibly randomised thresholds on the ROC convex hull.", "What the post-processed point costs in calibration (PPV) terms."],
    ["Pleiss et al. (2017) [@pleiss2017]", "Calibration is compatible with at most one error-rate constraint, achieved by withholding information.", "The frontier shape between the two extremes."],
    ["Corbett-Davies et al. (2017) [@corbettdavies2017]", "Fairness constraints as constrained utility maximisation; group thresholds are optimal under parity constraints.", "Empirical size of the cost across populations."],
    ["Menon & Williamson (2018) [@menon2018]", "Cost of fairness characterised via the alignment of the target and sensitive-attribute class-probability functions.", "Measured exchange rate between AUC and disparity."],
    ["Kamiran & Calders (2012) [@kamiran2012]", "Reweighing training instances to remove dependence between label and group.", "Whether reweighing moves the frontier at matched AUC."],
    ["Agarwal et al. (2018) [@agarwal2018]", "Reductions approach: fair classification as a sequence of cost-sensitive problems (exponentiated gradient).", "Whether its randomised classifier lies inside the frontier of AUC-matched unconstrained models."],
    ["Zhang, Lemoine, Mitchell (2018) [@zhang2018]", "Adversarial debiasing for in-processing fairness.", "Whether its operating point lies inside the AUC-matched frontier (Section 3.5.3)."],
    ["Friedler et al. (2019) [@friedler2019]", "Benchmark of fairness interventions; results sensitive to splits and preprocessing.", "Comparisons controlled for AUC with uncertainty bands."],
    ["Ding, Hardt, Miller, Schmidt (2021) [@ding2021]", "folktables: ACS-derived tasks across all states replacing UCI Adult.", "Use of the state dimension as an independent variable for Δp."],
    ["Bell et al. (2023) [@bell2023]", "With small relaxations, the impossibility allows many approximately fair models in practice.", "A full frontier with bootstrap bands and a theory overlay."],
    ["Hsu et al. (2022) [@hsu2022]", "Optimisation framework to push the limits of simultaneous fairness criteria.", "Whether the limits found match a closed-form prediction state by state."],
    ["Corbett-Davies & Goel (2018) [@corbettdavies2018]", "Critical review: classification parity and calibration can both be poor goals; thresholds on calibrated risk are often preferable.", "Which parity is achievable at what cost on a given task."],
    ["Obermeyer et al. (2019) [@obermeyer2019]", "A health algorithm predicting cost (a proxy) instead of need understated Black patients' illness; changing the label removed much of the bias.", "How much a label correction moves the fairness frontier, as opposed to the model."],
    ["Fogliato, Chouldechova, G'Sell (2020) [@fogliato2020]", "Fairness evaluation is sensitive to biased, noisy labels.", "Size of the label-noise effect relative to modelling choices."],
    ["Jiang & Nachum (2020) [@jiang2020]", "Identifying and correcting label bias by re-weighting.", "Same comparison in frontier terms."],
  ];

function ch2() {
  const lit = LIT;
  return [
    H1("Review of Literature"),
    P("The literature relevant to this project falls into four groups: the impossibility results themselves, the COMPAS debate that motivated them, fairness interventions, and benchmarks or relaxations that touch the frontier question. The review is organised around one question for every paper: *what does it leave unknown that a measured frontier could answer?* {T:Literature triage} summarises eighteen works in that form (Appendix A holds the full triage)."),
    H2("2.1", "Impossibility results"),
    P("Chouldechova [@chouldechova2017] observed that for any binary classifier the false-positive rate of a group is fixed by its base rate *p*, its positive predictive value and its false-negative rate:"),
    EQ("FPR = [ *p* / (1 − *p*) ] · [ (1 − PPV) / PPV ] · (1 − FNR)        (2.1)"),
    P("If two groups have different base rates, then equal PPV and equal FNR force unequal FPR. Kleinberg, Mullainathan and Raghavan [@kmr2017] proved the score-level version. A score that is calibrated within groups and *balanced*, meaning it has equal mean score among the positives of both groups and among the negatives of both groups, exists only if base rates are equal or prediction is perfect. They also state an approximate version, in which near-calibration and near-balance force near-equal base rates or near-perfect prediction. Pleiss et al. [@pleiss2017] showed that calibration is compatible with only one error-rate constraint, and only by discarding information. Together, these results establish *that* a trade-off exists. They do not say how steep it is."),
    H2("2.2", "The COMPAS debate"),
    P("ProPublica's analysis [@angwin2016, @larson2016] reported that among defendants who did not re-offend, 44.9 % of Black defendants but only 23.5 % of White defendants were labelled medium or high risk. The vendor's rebuttal pointed out that the score was roughly calibrated, with similar PPV across groups. Both statements are true at once, which is exactly what Equation (2.1) predicts when re-arrest base rates differ (0.51 vs 0.39 in this data). Dressel and Farid [@dressel2018] further showed that the tool's accuracy was matched by simple models. That matters here because the frontier depends on AUC, not on the particular model."),
    H2("2.3", "Fairness interventions"),
    P("Interventions are usually grouped by where they act. Pre-processing changes the data, for example by reweighing [@kamiran2012]. In-processing changes the training objective, for example through reductions [@agarwal2018] or adversarial debiasing [@zhang2018]. Post-processing changes the decision rule, for example with group-specific randomised thresholds [@hardt2016]. Corbett-Davies et al. [@corbettdavies2017] and Menon and Williamson [@menon2018] analyse the cost of imposing constraints, and Corbett-Davies and Goel [@corbettdavies2018] argue that parity constraints are often poor objectives in their own right. A recurring weakness of empirical comparisons, documented by Friedler et al. [@friedler2019], is that methods are compared without holding predictive power fixed. A method that lowers AUC will usually look \"fairer\" on some metric simply because it predicts less, and this is indistinguishable from moving the frontier unless AUC is matched."),
    H2("2.4", "Data, relaxations and label bias"),
    P("Ding et al. [@ding2021] introduced folktables to replace the UCI Adult data with ACS-based tasks available for every state, and noted that fairness conclusions vary across states. Bell et al. [@bell2023] and Hsu et al. [@hsu2022] showed that relaxed versions of the criteria can often be met approximately. Fogliato et al. [@fogliato2020] and Jiang and Nachum [@jiang2020] showed that biased labels distort both measured fairness and learned models. The clearest real case is Obermeyer et al. [@obermeyer2019]: a widely used health-care algorithm predicted *cost* as a proxy for *need*, and because less was spent on equally sick Black patients, the proxy label built the disparity into the model. Changing the label, not the model, removed much of the bias. Hypothesis H4 asks the frontier version of that question."),
    ...TABLE("Literature triage: what each work leaves unknown", ["Work", "Key result", "What is unknown"], lit, [2300, 3600, 3126], { size: 18 }),
    H2("2.5", "Gap addressed"),
    P("No study in {T:Literature triage} constructs the achievable region of a real task as an object with uncertainty, across many naturally occurring base-rate gaps, with fairness methods compared at matched AUC and a closed-form prediction to test against. This project builds that object. It also asks a question that only that object can answer: does anything a modeller does move the frontier, or does everything only move along it?"),
  ];
}

function ch3analysis(N) {
  return [
    H1("Description"),
    P("This chapter is the main body of the report. Section 3.1 analyses the system's actors, data and data flow. Section 3.2 gives its design. Section 3.3 explains the method, including the theory. Section 3.4 lists hardware and software, and Section 3.5 reports the results."),
    H2("3.1", "Analysis"),
    P("The system has three external actors ({F:Use-case}). The **researcher** runs the analysis. The **supervisor or examiner panel** needs to inspect and regenerate any result. The **U.S. Census Bureau** is the source of the ACS microdata. Every use case ends in a file that can be regenerated from raw data by one script, which is the reproducibility requirement of the specification [@spec]."),
    ...FIG(F + "diag_usecase.png", "Use-case diagram of the frontier analysis system", 5.6),
    P("{F:Entity–relationship} shows the entities the system stores and how they relate. A **run** is one (state, group definition, seed) combination. Each run holds five **model fits**, each with two sets of **group metrics**. Each run also holds several **operating points** (one per model and one per intervention) and exactly one **frontier**. Every run, including those excluded, is written to a registry (Appendix G)."),
    ...FIG(F + "diag_er.png", "Entity–relationship diagram of stored results", 4.6),
    P("{F:data-flow} is the level-1 data-flow diagram. Census person records are fetched and filtered to the ten ACSIncome features (process 1.0). Each state is split and the model zoo is matched on AUC (2.0). The test-set scores of the matched models generate every admissible decision rule, and the Pareto frontier is extracted (3.0). A paired bootstrap produces bands and hypothesis checks, which are written to the run store and the registry (4.0). The analysis stage then builds the atlas and figures (5.0). COMPAS enters through a separate reproduction process (6.0) whose only output is the reproduction table and figure."),
    ...FIG(F + "diag_dfd.png", "Level-1 data-flow diagram", 6.2),
    H3("Data dictionary"),
    ...TABLE("Data dictionary for the ACSIncome extract", ["Field", "Type", "Meaning"], [
      ["AGEP", "integer", "Age in years (ACSIncome keeps ages over 16)"],
      ["COW", "category", "Class of worker (private, government, self-employed, …)"],
      ["SCHL", "category", "Educational attainment (24 levels)"],
      ["MAR", "category", "Marital status"],
      ["OCCP", "category", "Occupation code (≈ 500 levels)"],
      ["POBP", "category", "Place of birth (state or country)"],
      ["RELP", "category", "Relationship to household reference person"],
      ["WKHP", "integer", "Usual hours worked per week"],
      ["SEX", "category", "Recorded sex (1, 2): group definition *sex*"],
      ["RAC1P", "category", "Recorded race (1 = White alone, 2 = Black alone, …): group definition *race*"],
      ["label", "binary", "1 if total person income (PINCP) > $50,000"],
      ["ST", "string", "State postal code (fifty states)"],
    ], [1500, 1400, 6126], { size: 20 }),
  ];
}

function ch3design() {
  return [
    H2("3.2", "Design"),
    P("The software is a small library, *frontier*, with a thin layer of scripts on top ({F:Block diagram}). The library separates concerns so that the theory module shares no code path with the empirical frontier construction. The only exception is the final arithmetic that turns operating points into disparity coordinates. This separation matters because the theory is used to *predict* the empirical frontier, and a shared bug would make the prediction look better than it is. There is no graphical user interface. The outputs are figures, tables and machine-readable result files."),
    ...FIG(F + "diag_block.png", "Block diagram of the frontier library and scripts", 5.6),
    P("{F:Flowchart} is the experimental flowchart. The two blocking gates come first. One is a reproduction of the published COMPAS figures, and the next step was not allowed until it passed. The other is a timestamped pre-registration of the analysis plan, committed as a git tag before any held-out state was analysed. Each (state, group definition, seed) combination is then processed identically. Combinations whose smaller group is too small to estimate are logged as excluded, never dropped silently."),
    ...FIG(F + "diag_flow.png", "Flowchart of the experimental protocol", 4.4),
  ];
}

function ch3method(N) {
  return [
    H2("3.3", "Implementation Methodology"),
    H3("3.3.1 Theory"),
    P("**Chouldechova identity.** Write a group's confusion matrix as TP, FP, FN, TN. Then *p* = (TP + FN)/*n*, PPV = TP/(TP + FP), FNR = FN/(TP + FN) and FPR = FP/(FP + TN). Since TP = (1 − FNR)·*np* and FP = TP·(1 − PPV)/PPV, dividing FP by the number of negatives *n*(1 − *p*) gives Equation (2.1) directly. For two groups with the same PPV and FNR, subtracting the two copies of (2.1) gives"),
    EQ("FPR_{A} − FPR_{B} = [(1 − PPV)(1 − FNR) / PPV] · (*p*_{A} − *p*_{B}) / [(1 − *p*_{A})(1 − *p*_{B})]        (3.1)"),
    P("This is zero only if *p*_{A} = *p*_{B}, PPV = 1 or FNR = 1. Both of the last two are degenerate. The full longhand derivation is in Appendix B, and a SymPy script checks Equation (3.1) symbolically."),
    P("**KMR theorem.** Let *R* ∈ [0, 1] be a score. For group *g* write *x*_{g} = E[*R* | *Y* = 0, *g*] and *y*_{g} = E[*R* | *Y* = 1, *g*]. Balance requires *x*_{A} = *x*_{B} and *y*_{A} = *y*_{B}. Calibration within the group implies calibration *in the large*, E[*R* | *g*] = *p*_{g}, which in these terms reads"),
    EQ("(1 − *p*_{g}) *x*_{g} + *p*_{g} *y*_{g} = *p*_{g}        (3.2)"),
    P("With balance, (3.2) gives one straight line in the (*x*, *y*) plane per group, and every such line passes through (0, 1). Subtracting the two lines gives (*p*_{A} − *p*_{B})(*y* − *x* − 1) = 0. So either the base rates are equal, or *y* − *x* = 1, which means *x* = 0 and *y* = 1: perfect prediction. Note that the proof uses only calibration in the large, which is weaker than the within-group calibration KMR assume. The theorem therefore holds under a weaker hypothesis."),
    P("**Approximate bound (derived here).** Relax calibration to |E[*R* | *g*] − *p*_{g}| ≤ ε and balance to |*x*_{A} − *x*_{B}| ≤ η and |*y*_{A} − *y*_{B}| ≤ η. Write *e*_{g} for the calibration error and *s*_{g} = *y*_{g} − *x*_{g} for the score separation. Equation (3.2) with error becomes *p*_{g} = (*x*_{g} − *e*_{g}) / (1 − *s*_{g}). Subtracting the two groups and bounding each term gives"),
    EQ("|*p*_{A} − *p*_{B}| ≤ (η + 2ε + 2η *p*_{B}) / (1 − *s*_{A})        (3.3)"),
    P("The bound also holds with the groups swapped, and the smaller of the two is used. Read in reverse, it says that a score with base-rate gap Δ*p* and separation *s* must violate balance by at least η ≥ [(1 − *s*)Δ*p* − 2ε] / (1 + 2*p*_{B}). Section 3.5.2 measures how tight this is on real models."),
    P("**Predicted frontier.** To predict the frontier from (Δ*p*, AUC) alone, each group's score is modelled as equal-variance binormal. The positives are N(μ, 1) and the negatives N(0, 1), with μ = √2 · Φ^{−1}(AUC) so that the model's AUC equals the group's measured AUC. Sweeping thresholds gives each group's ROC curve in closed form. The same rule pairing, admissibility constraints and Pareto extraction used for real data (Section 3.3.4) then give a predicted frontier. The only inputs are *p*_{A}, *p*_{B}, AUC_{A} and AUC_{B}, plus the group sizes."),
    P("**Convexity.** For each group, the set of (FPR, TPR) pairs reachable by randomised rules is the region under the ROC convex hull. A mixture of two rules reaches the corresponding mixture of their operating points, so this set is convex. The joint set for two groups is a product of convex sets and hence also convex. The image in disparity space need *not* be convex, however, because PPV = *p*TPR / [*p*TPR + (1 − *p*)FPR] is a linear-fractional rather than a linear function. Section 3.5.2 gives an explicit counterexample, computed from exact population ROC curves so that sampling noise plays no part."),
    H3("3.3.2 Data and splits"),
    P(`The ACSIncome extract contains ${N.acs_rows} person records across the fifty states (Puerto Rico excluded; DC is not offered by folktables). Each state is split 50/20/30 into training, validation and test sets, stratified on group × label so that every split has the same group composition. For compute reasons, training is capped at 30,000 rows and testing at 60,000 rows per state (Appendix H). A (state, group definition) combination is excluded if the smaller group has fewer than 300 test rows. The threshold was fixed in the pre-registration, before any held-out state was seen.`),
    P("**Datasets and scope.** Two fifty-state ACS tasks give large-*N* evidence: ACSIncome as the primary task and ACSPublicCoverage (1,123,374 records) as the replication. COMPAS is used only as a reproduction target, because its outcome, re-arrest, is a policing-dependent proxy for offending. HMDA mortgage data, which the specification lists for large-*N* confirmation, was not used; the two ACS tasks fill that role, and the substitution is logged as deviation 5."),
    H3("3.3.3 AUC-matched model zoo"),
    P("Five score models are trained: L1-regularised logistic regression; LightGBM gradient boosting [@lightgbm]; a random forest; a two-layer perceptron (64 and 32 units); and the same logistic regression trained with Kamiran–Calders reweighing [@kamiran2012], which is the pre-processing intervention. Each model has a single *capacity knob*:"),
    BL("the inverse L1 penalty *C* for the two linear models;"),
    BL("the number of trees for boosting, with the trees themselves shrinking below fifteen trees;"),
    BL("the maximum number of leaf nodes for the forest;"),
    BL("the L2 penalty α for the perceptron."),
    P("For the two tree models, a second, continuous knob (the fraction of features considered) is used when neighbouring integer settings straddle the target. Matching proceeds in two steps. First, every model is fitted at full capacity, and the target AUC is set to the lowest of these validation AUCs minus 0.002. Second, each model's knob is bisected until its *validation* AUC is within ±0.005 of the target. Test data are never touched during matching. Models that cannot be matched are recorded as unmatched and left out of the frontier comparisons. The tolerance is never relaxed after the fact."),
    P("Two further interventions produce randomised *decisions* rather than scores, so they are evaluated as operating points against the matched frontier rather than being matched themselves. These are exponentiated-gradient reductions [@agarwal2018] (in-processing; equalised-odds and demographic-parity constraints) a post-processing threshold optimiser [@hardt2016], and adversarial debiasing [@zhang2018] (in-processing, added as deviation 3). To keep the comparison fair, the reductions method uses the matched logistic regression's capacity as its base learner. An earlier development version used a full-capacity base learner. That version appeared to sit inside the frontier, but only because it had more predictive power than the matched zoo, which is exactly the confound that AUC matching exists to remove."),
    H3("3.3.4 Achievable region and frontier"),
    P("For each matched model and each group, two kinds of operating point are computed on the test split:"),
    BL("200 *deterministic* rules, each a single threshold placed at a quantile of that group's scores;"),
    BL("200 *randomised* rules spaced along the upper convex hull of the group's ROC curve. Each is a mixture of two thresholds, which is exactly the set used by equalised-odds post-processing [@hardt2016, @fawcett2006]."),
    P("Every pair of group operating points (about 160,000 per model) defines a decision rule. A rule is *admissible* if both groups have at least 2 % predicted positives, which keeps PPV defined and rules out the trivial \"reject everyone\" rule. Its overall accuracy must also be within two points of the best admissible rule. Without an accuracy floor the frontier would be meaningless, because trivial rules can reach the origin. For every admissible rule the coordinates (*x*, *y*) are computed, and the frontier is the lower-left Pareto set of these points. The *pooled* frontier uses the union of all matched models' rules."),
    P("Two scalar summaries are reported. The headline is **d∗**, the frontier's distance from the origin, which is zero exactly when all criteria can be met together. The secondary summary is the least error-rate gap attainable while |ΔPPV| ≤ 0.02."),
    H3("3.3.5 Uncertainty and hypothesis tests"),
    P(`Uncertainty comes from a stratified (group × label) **paired bootstrap** of the test split [@efron1993]. The development state uses ${N.boot_dev} resamples and five seeds, and the sweep uses ${N.boot_sweep} resamples and five seeds. In each resample every model is re-evaluated on the same rows, so differences between models are paired. Thresholds are held fixed from the full test split. The tests are those pre-registered (Appendix E):`),
    BL("**H1:** a point (a model's deployed rule at threshold 0.5, or an intervention) counts as *inside* the frontier only if its error-rate gap lies below the 2.5th bootstrap percentile of the frontier value at that point's own |ΔPPV| and *at least its own accuracy*. For a model, the frontier is built from the *other* models (leave-one-out)."),
    BL("**H2:** across states, weighted least squares of *d*∗ on Δ*p*, AUC and their interaction, with an F-test for added terms (the AUC gap between groups, the log of the smaller group's size, and *p*_{A}). Pairs of states with near-identical Δ*p* and AUC are also checked for distinguishable frontiers."),
    BL("**H3:** the paired bootstrap difference in *d*∗ between each model and logistic regression. A 95 % interval that excludes zero counts as a frontier shift."),
    BL("**H4:** a fraction *r* ∈ {5, 10, 15} % of group-B positives is recorded as negative, and the resulting shift in *d*∗ is compared with the spread of *d*∗ across the matched models."),
  ];
}

function ch3hw(N) {
  return [
    H2("3.4", "Details of Hardware & Software"),
    ...TABLE("Hardware used", ["Item", "Specification", "Used for"], [
      ["Development and experiment machine", "Linux, 2 vCPU, 7 GB RAM (cloud workspace)", "All model fitting, bootstrap and sweep runs"],
      ["Student laptop", "Apple MacBook (Apple silicon), macOS", "Downloading ACS microdata from the Census Bureau; repository copy"],
    ], [2600, 3400, 3026], { size: 20 }),
    ...TABLE("Software used", ["Package", "Version", "Role"], N.software, [2400, 1400, 5226], { size: 20 }),
    P("{T:Technology choices} justifies each technology choice against the alternatives that were considered."),
    ...TABLE("Technology choices and alternatives considered", ["Need", "Chosen", "Alternatives considered", "Reason for the choice"], [
      ["Data access", "folktables + Parquet", "Raw Census CSVs; UCI Adult", "Same task in every state (the independent variable); Adult is a single 1994 snapshot"],
      ["Gradient boosting", "LightGBM", "XGBoost", "Comparable accuracy, faster on categorical codes, and a simple tree-count knob for AUC matching"],
      ["Fairness methods", "Fairlearn", "AIF360", "Maintained reductions, post-processing and adversarial implementations with a scikit-learn API; AIF360 covers the same methods with heavier dependencies"],
      ["Frontier extraction", "Own NumPy implementation", "paretoset package", "The spec prefers an own implementation with unit tests; needs randomised ROC-hull rules, which off-the-shelf tools lack"],
      ["Uncertainty", "Hand-rolled paired bootstrap", "arch; scipy.stats.bootstrap", "Must resample group × label strata and re-evaluate every model on the same rows (pairing)"],
      ["Symbolic check", "SymPy", "Mathematica; hand only", "Open source; machine check alongside the hand derivation (spec §13)"],
      ["Experiment tracking", "Scripted CSV run registry", "MLflow", "316+ runs with one status line each; a CSV is reviewable in the report and in Git"],
      ["Orchestration", "Makefile + Python driver", "Snakemake + SLURM", "Single 2-core machine, no cluster booked; one command per stage, resumable"],
      ["Data versioning", "SHA-256 checksums + lockfile", "DVC", "Two Parquet files of 10 MB and 7 MB; checksums pin them exactly without a DVC remote"],
    ], [1500, 1700, 1900, 3926], { size: 18 }),
    P(`The repository pins its dependencies in *requirements.txt*. The repository is public at ${N.repo}. Exact package versions are pinned in *requirements-lock.txt*, and the data files are pinned by SHA-256 checksums (*docs/data_checksums.sha256*). The command *make all* runs every step in order: unit tests, theory checks, COMPAS reproduction, development runs, sweep, label-noise study, analysis and figures. The whole pipeline used ${N.core_hours} core-hours (Appendix H). Thirteen unit tests check the frontier code against cases with known answers. Identical groups must reach the origin. Perfect prediction must reach the origin even with unequal base rates. A base-rate gap combined with imperfect prediction must stay away from it. Randomisation must never make the frontier worse. The predicted frontier must shrink with AUC and grow with Δ*p*.`),
  ];
}

function ch4(N) {
  return [
    H1("Future Work"),
    P("The project leaves three research questions for the next semester, each a direct extension of the frontier object built here:"),
    NL("**Intersectional and multi-group frontiers.** With *k* groups the disparity space has many more axes. Pairwise gaps no longer summarise it, and the impossibility binds harder. Extending the construction to race × sex partitions needs a summary such as the maximum pairwise gap, and much larger samples for the smallest cells. Most states fail the size threshold even for the binary race definition used here.", "fw"),
    NL("**Frontiers under distribution shift.** ACS is released every year. Fitting the zoo on one year and tracing the frontier on the next would show whether a policy chosen on one year's frontier stays on the next year's, or drifts inside or outside it.", "fw"),
    NL("**Frontiers with abstention.** If a system may defer some cases to a human, the decision space gains a third option and the achievable region changes shape. The theory then needs a three-outcome version of Equation (2.1), and the empirical construction needs a cost model for deferral.", "fw"),
    P("Four engineering extensions would also strengthen the current results. The adversarial-debiasing arm needs its own capacity matching and a training schedule that does not collapse, so that it can be tested against the frontier in every run rather than in two. The bootstrap and seed counts of the sweep could be restored to the development-state level, given more compute. A score model with group-specific variances (binormal with unequal variances, or a beta model) would make the closed-form prediction usable for low-AUC tasks such as ACSPublicCoverage. And the label-noise study could be repeated with noise models estimated from external validation data rather than injected."),
    H2("4.1", "Conclusion"),
    ...N.conclusion.map(t => P(t)),
  ];
}

module.exports = { LIT, ch1, ch2, ch3analysis, ch3design, ch3method, ch3hw, ch4 };
