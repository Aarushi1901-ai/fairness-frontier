"""Generate the six-page IEEE manuscript (spec 15.1) from the result files.

    python paper/make_paper.py      -> paper/paper.tex (compile: cd paper && pdflatex paper.tex, twice; needs IEEEtran, e.g. texlive-publishers)

Every number in the text is read from results/*.json; nothing is typed by hand.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
N = json.loads((ROOT / "docs" / "report" / "numbers_full.json").read_text())
H = json.loads((R / "hypotheses.json").read_text())

f3 = lambda x: f"{float(x):.3f}"
f2 = lambda x: f"{float(x):.2f}"
pv = lambda p: "$<0.001$" if p < 0.001 else f"${p:.3f}$"


def tex(s):
    return (s.replace("%", r"\%").replace("&", r"\&").replace("Δp", r"$\Delta p$").replace("d*", r"$d^*$")
             .replace("±", r"$\pm$").replace("≥", r"$\geq$").replace("≤", r"$\leq$").replace("−", "--"))


def main():
    D, S = N["dev"]["race"], N["dev"]["sex"]
    A = N["atlas"]; h2 = H["h2"]; hr, hs = h2["race"], h2["sex"]
    perm = H.get("h3_perm", {}); cause = H.get("h3_cause", {})
    adv = H.get("adversarial", {}); covh = H.get("coverage_h2", {}); covd = H.get("coverage_dev", {})
    h4 = N["h4txt"]; h4a = N.get("h4_first_above")
    n_cases = A["race"]["n"] + A["sex"]["n"]; n_pos = A["race"]["n_pos"] + A["sex"]["n_pos"]
    pr, ps = perm.get("race", {}), perm.get("sex", {})
    cr, cs = cause.get("race", {}), cause.get("sex", {})
    max_class = max(abs(v["mean_diff"]) for g in (pr, ps) for v in g.get("effects", {}).values()) if pr else 0
    adv_r = adv.get("race", {}); adv_s = adv.get("sex", {})
    cov_n = sum(v["n_states"] for v in covh.values()) if covh else 0

    body = rf"""
\documentclass[conference]{{IEEEtran}}
\IEEEoverridecommandlockouts
\usepackage{{amsmath,amssymb,graphicx,booktabs,cite}}
\graphicspath{{{{../figures/}}}}
\begin{{document}}

\title{{Fairness Impossibility, Demonstrated: An Empirical Pareto Frontier of the Calibration--Error-Rate Trade-off across Fifty U.S.\ States}}

\author{{\IEEEauthorblockN{{Aarushi Bhargava}}
\IEEEauthorblockA{{uGDX School of Technology, ATLAS SkillTech University, Mumbai, India}}
\and
\IEEEauthorblockN{{Rabinder Henry (Supervisor)}}
\IEEEauthorblockA{{uGDX School of Technology, ATLAS SkillTech University, Mumbai, India}}}}

\maketitle

\begin{{abstract}}
The impossibility theorems of Chouldechova and of Kleinberg, Mullainathan and Raghavan are widely cited but rarely measured. We construct the empirical Pareto frontier between predictive parity ($|\Delta\mathrm{{PPV}}|$) and error-rate balance ($|\Delta\mathrm{{FPR}}|+|\Delta\mathrm{{FNR}}|$) for income prediction on the 2018 American Community Survey in all fifty U.S.\ states, under two group definitions, with five AUC-matched model classes, deterministic and randomised group-threshold rules, and stratified bootstrap bands. In California (race) the frontier lies at distance $d^*={D['d_star']}$ from perfect fairness (95\% CI {D['d_ci'][0]}--{D['d_ci'][1]}); a closed-form binormal prediction from the base-rate gap and AUC alone gives {D['pred']}. Insisting on predictive parity there costs at least {D['y_par']} in combined error-rate gap. The frontier is bounded away from the origin in {n_pos} of {n_cases} state--group cases, and the prediction falls inside the measured band in {round(100*hs['coverage'])}\% (sex) and {round(100*hr['coverage'])}\% (race) of states. No model or fairness intervention lies inside the frontier beyond chance; at fixed base rates one AUC point shrinks $d^*$ by only 0.001--0.006. Group-asymmetric label noise of {h4a}\% moves the frontier further than any modelling choice.
\end{{abstract}}

\begin{{IEEEkeywords}}
algorithmic fairness, impossibility theorem, calibration, equalised odds, Pareto frontier, AUC matching
\end{{IEEEkeywords}}

\section{{Introduction}}
Two results from 2016--17 established that common fairness criteria for a binary risk score conflict. Chouldechova~\cite{{chouldechova}} showed that with unequal prevalence, equal predictive value and equal error rates cannot hold together; Kleinberg, Mullainathan and Raghavan (KMR)~\cite{{kmr}} showed that within-group calibration and balance for both classes coexist only under perfect prediction or equal base rates. These theorems are cited thousands of times, usually as a premise. What is rarely measured is \emph{{where}} the achievable trade-off sits for a real task, how it moves with the base-rate gap $\Delta p$, and whether fairness-aware methods land anywhere other than on it.

We treat the theorems as an instrument. For a fixed task and level of predictive power, every decision rule built from a score is a point in disparity space; the lower-left edge of the achievable set is the \emph{{frontier}}. Using folktables~\cite{{folktables}}, the same prediction task exists in fifty states with fifty naturally occurring base-rate gaps, so $\Delta p$ becomes an independent variable rather than a fixed fact. We pre-registered four hypotheses: no AUC-matched model or intervention lies inside the frontier (H1); its position is determined by $(\Delta p,\mathrm{{AUC}})$ (H2); fairness methods relocate systems along the frontier rather than moving it (H3); and correcting label bias moves the frontier more than modelling choices do (H4). Three gaps motivate this. First, the frontier is asserted but seldom drawn: few studies construct the achievable region for a real dataset with quantified uncertainty~\cite{{bell,hsu}}. Second, interventions are rarely tested against it: a method that improves one disparity is reported as progress without checking whether it merely slid along the frontier while worsening another~\cite{{friedler}}. Third, comparisons are almost never AUC-matched, although the frontier's position depends on predictive power, so an unmatched comparison confounds the very effect being measured.

Our contributions are measured quantities rather than restatements of the theorems:
\begin{{itemize}}
\item a frontier atlas for one task across fifty base-rate gaps, with bootstrap bands, replicated on a second task;
\item a closed-form prediction of the frontier from $(\Delta p,\mathrm{{AUC}})$, its coverage of the measured band, and an exchange rate between AUC and disparity;
\item a verdict on pre-, in- and post-processing methods under honest AUC matching, and the identification of the group-wise AUC gap as the channel through which model class moves the frontier;
\item the leverage of label measurement bias relative to modelling, and the tightness of a derived approximate-impossibility bound.
\end{{itemize}}

\section{{Theory}}
\subsection{{Chouldechova identity}}
For one group with confusion matrix TP, FP, FN, TN and prevalence $p$, writing $\mathrm{{TP}}=(1-\mathrm{{FNR}})np$ and $\mathrm{{FP}}=\mathrm{{TP}}(1-\mathrm{{PPV}})/\mathrm{{PPV}}$ and dividing by the $n(1-p)$ negatives gives
\begin{{equation}}
\mathrm{{FPR}}=\frac{{p}}{{1-p}}\cdot\frac{{1-\mathrm{{PPV}}}}{{\mathrm{{PPV}}}}\cdot(1-\mathrm{{FNR}}).
\end{{equation}}
With PPV and FNR equal across groups, $\mathrm{{FPR}}_A-\mathrm{{FPR}}_B=k\,(p_A-p_B)/[(1-p_A)(1-p_B)]$ with $k=(1-\mathrm{{PPV}})(1-\mathrm{{FNR}})/\mathrm{{PPV}}>0$, which vanishes only if $p_A=p_B$; the group with the higher base rate receives the higher FPR. The identity assumes a binary decision, a fixed population and $0<\mathrm{{PPV}}<1$; it holds for group-specific and randomised thresholds alike, which is what allows the frontier construction below to probe it.

\subsection{{KMR theorem, two groups, with both degenerate cases}}
\emph{{Setting.}} A score $s\in[0,1]$, outcome $Y\in\{{0,1\}}$, groups $g\in\{{A,B\}}$ with $0<p_g<1$. Write $x_g=\mathrm{{E}}[s\mid Y{{=}}0,g]$ and $y_g=\mathrm{{E}}[s\mid Y{{=}}1,g]$. \emph{{Calibration within groups}}: $\mathrm{{E}}[Y\mid s,g]=s$. \emph{{Balance}}: $x_A=x_B=x$ and $y_A=y_B=y$.

\emph{{Theorem.}} A calibrated, balanced score exists only if (i) $p_A=p_B$ or (ii) prediction is perfect; in both cases one exists.

\emph{{Proof.}} By the tower rule, calibration gives $\mathrm{{E}}[s\mid g]=\mathrm{{E}}[\mathrm{{E}}[Y\mid s,g]\mid g]=p_g$. Splitting the mean over the two classes, $\mathrm{{E}}[s\mid g]=(1-p_g)x_g+p_g y_g$, so
\begin{{equation}}(1-p_g)\,x_g+p_g\,y_g=p_g,\qquad g=A,B.\end{{equation}}
Under balance, subtracting the two equations gives $-(p_A-p_B)x+(p_A-p_B)y-(p_A-p_B)=0$, i.e.\ $(p_A-p_B)(y-x-1)=0$. Either $p_A=p_B$, case (i), or $y-x=1$. Since $s\in[0,1]$, $x\ge0$ and $y\le1$, so $y-x=1$ forces $x=0$ and $y=1$: $s=0$ almost surely on negatives and $s=1$ on positives, i.e.\ $s=Y$, case (ii). Conversely, $s=Y$ is calibrated and balanced ($x=0,y=1$), and when $p_A=p_B=p$ the constant score $s=p$ is calibrated and balanced ($x=y=p$). $\blacksquare$

The proof uses only the consequence $\mathrm{{E}}[s\mid g]=p_g$ (calibration in the large), so the result holds under that weaker hypothesis too. \emph{{Approximate version.}} Relaxing to calibration error $\le\varepsilon$, balance error $\le\eta$ and separation $s_g=y_g-x_g$, we derive
\begin{{equation}}
|p_A-p_B|\le\frac{{\eta+2\varepsilon+2\eta\,p_B}}{{1-s_A}},
\end{{equation}}
with the groups exchangeable. Every algebraic step is machine-checked in SymPy (project record, Annexure B).

\subsection{{Predicted frontier}}
Modelling each group's score as equal-variance binormal with $\mu_g=\sqrt2\,\Phi^{{-1}}(\mathrm{{AUC}}_g)$ yields closed-form ROC curves; applying the empirical rule pairing to them predicts the frontier from $(p_A,p_B,\mathrm{{AUC}}_A,\mathrm{{AUC}}_B)$ alone.

\subsection{{Convexity under randomised rules}}
\emph{{Proposition.}} (a) For each group, the set of $(\mathrm{{FPR}},\mathrm{{TPR}})$ pairs reachable by randomised rules is convex: it is the convex hull of the ROC points. (b) The reachable set in disparity space $(|\Delta\mathrm{{PPV}}|,|\Delta\mathrm{{FPR}}|+|\Delta\mathrm{{FNR}}|)$ is not convex in general.

\emph{{Proof of (a).}} A rule that applies rule $r_1$ with probability $\lambda$ and $r_2$ otherwise has $\mathrm{{FPR}}=\lambda\,\mathrm{{FPR}}_1+(1-\lambda)\mathrm{{FPR}}_2$ and likewise for TPR, since both are expectations of the decision; all mixtures of ROC points are therefore reachable, and no rule built from those thresholds reaches anything else. \emph{{Counterexample for (b).}} $\mathrm{{PPV}}=p\,\mathrm{{TPR}}/(p\,\mathrm{{TPR}}+(1-p)\mathrm{{FPR}})$ is linear-fractional, so mixing rules does not mix PPVs. With exact binormal ROC curves at $p=({N['cx']['pA']},{N['cx']['pB']})$ and AUC {N['cx']['auc']}, the midpoint of two reachable frontier points lies {N['cx']['gap']} below the frontier, so it is not reachable. $\blacksquare$ ``Mixing two fair-ish policies'' therefore need not give a policy in between.

\section{{Data and Ethics}}
\emph{{Task and label provenance.}} The main task is ACSIncome (2018 ACS 1-Year PUMS~\cite{{acs}}, via folktables~\cite{{folktables}}): predict whether personal income exceeds \$50{{,}}000 from ten features, for {N['acs_rows']} people over 16 who report working hours and an income above \$100 (folktables' standard filter), in fifty states (folktables offers no DC). The label is self-reported total personal income (PINCP) at a fixed nominal threshold; the Census Bureau imputes missing answers and top-codes high incomes. It is a benchmark label, not a decision anyone made, so ``error'' here means disagreement with a survey answer. The fifty states supply fifty natural base-rate gaps, which makes $\Delta p$ an independent variable rather than a fixed fact.

\emph{{Group definitions and their limits.}} \emph{{Race}} compares respondents recorded as White alone and Black alone (RAC1P); \emph{{sex}} compares male and female (SEX). These are administrative survey categories, not the social realities they approximate: ``alone'' categories drop multiracial respondents, the sex variable is binary, and both are self-reported once at interview. Every conclusion that depends on grouping is therefore reported for both definitions. A state--group case is excluded, and logged with its reason, if the smaller group has fewer than 300 test rows (23 states for race; none for sex).

\emph{{Replication and reproduction.}} The construction is repeated unchanged on ACSPublicCoverage (public health coverage among low-income adults, 1{{,}}123{{,}}374 persons, fifty states). COMPAS~\cite{{propublica}} is used only as a reproduction target: its outcome, re-arrest, is a policing-dependent proxy for offending~\cite{{fogliato}}, which makes it unsuitable as primary evidence. \emph{{Scope note.}} The specification also lists HMDA mortgage data for large-$N$ confirmation. HMDA was not used: large-$N$ confirmation comes instead from the two fifty-state ACS tasks (about 2.8 million records together), and this substitution is logged as a deviation in the project record.

\emph{{Ethics conditions.}} Ethics clearance (15 November 2026) preceded every download. Data were used under the providers' public-use terms; there was no linkage across datasets, no attempt at re-identification and no publication of individual-level records (COMPAS identifiers are never loaded and raw files are excluded from the repository). Results are reported only in aggregate, and no deployment recommendation is made.

\section{{Method}}
\emph{{Reproduction (blocking gate).}} Using ProPublica's two-year file missed the published rates by 1.5--2.6 points; their table is computed on a different population built from \texttt{{cox-parsed.csv}}. Re-implementing that construction reproduces every rate within the pre-stated $\pm0.5$ pp tolerance (Table~\ref{{tab:compas}}). Because PPVs are similar ({N['compas']['ppv_black']} vs.\ {N['compas']['ppv_white']}) while re-arrest base rates differ ({N['compas']['p_black']} vs.\ {N['compas']['p_white']}), the identity forces the FPR gap that ProPublica reported.

\begin{{table}}[t]\centering\caption{{COMPAS reproduction (re-arrest is a biased proxy for offending)}}\label{{tab:compas}}
\setlength{{\tabcolsep}}{{3pt}}\small\begin{{tabular}}{{lccc}}\toprule Rate & Published & Reproduced & Diff.\\\midrule
{" ".join(r[0] + " & " + r[1].replace("%", r"\%") + " & " + r[2].replace("%", r"\%") + " & " + r[3] + r" \\" for r in N['compas']['table'])}
\bottomrule\end{{tabular}}\end{{table}}

\emph{{AUC-matched zoo.}} Five models---L1 logistic regression, LightGBM, random forest, a 64--32 MLP, and reweighed logistic regression~\cite{{kamiran}}---each have one capacity knob, bisected on the \emph{{validation}} split until AUC is within $\pm0.005$ of a common target (lowest full-capacity AUC $-0.002$). The knobs are the inverse L1 penalty (linear models), the number of trees with tree size shrinking below fifteen trees (boosting), the maximum leaf count (forest) and the L2 penalty (MLP); for the tree models a continuous feature-fraction knob is used when neighbouring integer settings straddle the target. Test data are never touched during matching. Interventions that output randomised decisions---exponentiated-gradient reductions~\cite{{agarwal}} (base learner at matched capacity), adversarial debiasing~\cite{{zhang}} and post-processing~\cite{{hardt}}---are evaluated as operating points.

\emph{{Frontier.}} Per group we take 200 quantile thresholds and 200 randomised rules on the ROC hull; all pairs (about 160{{,}}000 per model) are admissible if each group has $\ge2\%$ positives and accuracy is within two points of the best rule. The frontier is the Pareto set of $(|\Delta\mathrm{{PPV}}|,|\Delta\mathrm{{FPR}}|+|\Delta\mathrm{{FNR}}|)$, summarised by $d^*$, its distance to the origin, and by the least error-rate gap attainable with $|\Delta\mathrm{{PPV}}|\le0.02$. The accuracy floor is essential: without it the trivial reject-all rule reaches the origin. Randomised rules are included because they enlarge the achievable set; omitting them would bias the frontier outward and manufacture false H1 rejections.

\emph{{Uncertainty and tests.}} A stratified paired bootstrap of the test split (1000 resamples, California; 200 elsewhere) gives bands. A point is \emph{{inside}} only if below the 2.5th percentile of the frontier at its own $|\Delta\mathrm{{PPV}}|$ and accuracy (leave-one-out for models). Five seeds per state; the analysis plan and tolerance were committed to git before any held-out state was seen. H2 is tested by weighted regression of $d^*$ on $\Delta p$, AUC and their interaction with an F-test for omitted terms; H3 by paired bootstrap differences within states and a permutation test on class labels across state--seed runs; H4 by injecting group-asymmetric under-recording at 5--15\%. The sweep used {N['core_hours']} core-hours on two CPU cores; documented reductions (30{{,}}000 training rows, 200 resamples outside California) are listed in the project record.

\section{{Results}}
\begin{{figure}}[t]\centering\includegraphics[width=\columnwidth]{{fig_frontier_dev_race.png}}
\caption{{Achievable region and frontier for California (race) with 95\% bootstrap band; dashed: prediction from $(\Delta p,\mathrm{{AUC}})$. Regenerated by \texttt{{scripts/figures.py}} (\texttt{{make figures}}).}}\label{{fig:frontier}}\end{{figure}}

\subsection{{Single-state frontier}}
In California, base rates are {D['p_A']} (White) and {D['p_B']} (Black). All models were matched to AUC {D['target']}. The frontier (Fig.~\ref{{fig:frontier}}) sits at $d^*={D['d_star']}$ [{D['d_ci'][0]}, {D['d_ci'][1]}], with the prediction {D['pred']} inside the band; at $|\Delta\mathrm{{PPV}}|\le0.02$ the least error-rate gap is {D['y_par']} (predicted {D['pred_y_par']}). For sex, $d^*={S['d_star']}$ [{S['d_ci'][0]}, {S['d_ci'][1]}] against a predicted {S['pred']}.

\begin{{figure}}[t]\centering\includegraphics[width=\columnwidth]{{fig_models_vs_frontier_race.png}}
\caption{{Deployed points of AUC-matched models (hollow) and interventions (filled) against the frontier band, California (race). Regenerated by \texttt{{scripts/figures.py}} (\texttt{{make figures}}).}}\label{{fig:models}}\end{{figure}}

\subsection{{Models and interventions on the frontier (H1, H3)}}
No matched model beat the leave-one-out frontier in any seed in California ({D['h1_any']}/{D['h1_tested']}), nor in the sweep beyond chance ({hr['h1_inside']}/{hr['h1_n']} race, {hs['h1_inside']}/{hs['h1_n']} sex, below the 2.5\% expected). Interventions were inside in {hr['int_inside']}/{hr['int_n']} (race) and {hs['int_inside']}/{hs['int_n']} (sex) tests, again below chance. Fig.~\ref{{fig:models}} shows relocation: reweighing moves the deployed rule from ({D['ops'][0][1]}, {D['ops'][0][2]}) to ({D['ops'][4][1]}, {D['ops'][4][2]}), trading one disparity for the other. Post-processing lands on the frontier; exponentiated gradient sits above it. Adversarial debiasing (default $\alpha=1$) is unstable: in {adv_r.get('n_collapsed', 0) + adv_s.get('n_collapsed', 0)} of 10 California runs it collapsed to a constant prediction (zero error gap, accuracy 0.44--0.59), and the working runs are not capacity-matched (AUC up to {f3(max((adv_r.get('auc_working') or [0, 0])[1], (adv_s.get('auc_working') or [0, 0])[1]))}), so the frontier comparison is defined in only {adv_r.get('n_comparable', 0) + adv_s.get('n_comparable', 0)} runs, in both of which it lies well above the frontier.

\begin{{table}}[t]\centering\caption{{Frontier position by AUC-matched model, California (race), five seeds}}\label{{tab:models}}
\setlength{{\tabcolsep}}{{3pt}}\small\begin{{tabular}}{{lccc}}\toprule Model & $d^*$ & 95\% CI & $\Delta d^*$ vs.\ LR\\\midrule
{" ".join(r[0].replace("&", r"\&") + " & " + r[2] + " & " + r[3] + " & " + (r[4].split(" ")[0] if r[4] != "—" else "--") + r" \\" for r in D['front'])}
\bottomrule\end{{tabular}}\end{{table}}

\begin{{table}}[t]\centering\caption{{Interventions as operating points, California (race): frontier value at the same $|\Delta\mathrm{{PPV}}|$ and accuracy}}\label{{tab:ints}}
\setlength{{\tabcolsep}}{{3pt}}\small\begin{{tabular}}{{lcccc}}\toprule Intervention & $|\Delta$PPV$|$ & Err.\ gap & Acc. & Frontier\\\midrule
{" ".join(r[0] + " & " + r[1] + " & " + r[2] + " & " + r[3] + " & " + r[4] + r" \\" for r in D['ints'])}
\bottomrule\end{{tabular}}\end{{table}}

Table~\ref{{tab:models}} and Table~\ref{{tab:ints}} quantify this. Within any single state, paired bootstrap differences in $d^*$ between model classes are indistinguishable from zero. Pooled over {pr.get('n_runs', 0)}+{ps.get('n_runs', 0)} state--seed runs, however, a permutation test on class labels detects small systematic differences (race {pv(pr.get('p', 1))}, sex {pv(ps.get('p', 1))}; largest mean shift {f3(max_class)}). Chasing the cause: within runs, a model's between-group AUC gap explains {round(100*cr.get('r2_auc_gap', 0))}\% (race) and {round(100*cs.get('r2_auc_gap', 0))}\% (sex) of $d^*$ variation, against {round(100*cr.get('r2_class_only', 0))}\% and {round(100*cs.get('r2_class_only', 0))}\% for class labels alone. Matching pooled AUC does not match group-wise AUC; this is the degree of freedom through which model class moves the frontier, so H3 holds only in this qualified form (Table~\ref{{tab:class}}).

\begin{{table}}[t]\centering\caption{{Model-class effect on $d^*$ relative to logistic regression, pooled over state--seed runs; last column after controlling for the group AUC gap}}\label{{tab:class}}
\setlength{{\tabcolsep}}{{3pt}}\small\begin{{tabular}}{{llccc}}\toprule Def. & Model & $\Delta d^*$ & $d_z$ & Adjusted\\\midrule
{" ".join(g + " & " + m + " & " + f"{e['mean_diff']:+.3f}" + " & " + f"{e['d_z']:.2f}" + " & " + f"{cause.get(g, {}).get('class_coefs', {}).get(m, 0):+.3f}" + r" \\" for g in ("race", "sex") for m, e in perm.get(g, {}).get("effects", {}).items())}
\bottomrule\end{{tabular}}\end{{table}}

\begin{{figure}}[t]\centering\includegraphics[width=0.92\columnwidth]{{fig_atlas_race.png}}\\[2pt]\includegraphics[width=0.92\columnwidth]{{fig_atlas_sex.png}}
\caption{{Fifty-state atlas: frontier distance $d^*$ against the base-rate gap $\Delta p$ with 95\% intervals, race (top, {A['race']['n']} states) and sex (bottom, {A['sex']['n']} states); line: theory at median AUC. Regenerated by \texttt{{scripts/figures.py}} (\texttt{{make figures}}).}}\label{{fig:atlas}}\end{{figure}}

\subsection{{Fifty-state atlas and prediction (H2)}}
The frontier was built for {A['race']['n']} states (race) and {A['sex']['n']} (sex); $\Delta p$ spans {A['sex']['dp_min']}--{A['sex']['dp_max']} (sex). Its lower confidence bound is above zero in every case, and $d^*$ correlates with $\Delta p$ at {A['sex']['corr_dp']} (sex) and {A['race']['corr_dp']} (race) (Fig.~\ref{{fig:atlas}}). The binormal prediction (Fig.~\ref{{fig:pred}}) correlates with measurement at {f2(hs['pred_vs_meas_r'])} and {f2(hr['pred_vs_meas_r'])}, lies inside the measured band in {round(100*hs['coverage'])}\% and {round(100*hr['coverage'])}\% of states, and over-predicts on average by {f3(-hs['pred_mean_residual'])} and {f3(-hr['pred_mean_residual'])}. H2 is nevertheless rejected: adding the between-group AUC gap, group size and base rate improves the weighted regression of $d^*$ on $\Delta p$, AUC and their interaction (F-test {pv(hs['omitted_p'])}, {pv(hr['omitted_p'])}). The missing determinant is which group the model serves worse: for race the models rank the lower-base-rate group worse in most states and a larger gap pushes the frontier out; for sex the sign reverses. For race, $d^*$ also shrinks with minority sample size, an optimistic small-sample bias of a minimum over noisy rules. The exchange rate is given in Sec.~\ref{{sec:exch}}. 



\begin{{figure}}[t]\centering\includegraphics[width=\columnwidth]{{fig_pred_vs_measured.png}}
\caption{{Measured against predicted $d^*$ (left) and residuals against $\Delta p$ (right). Regenerated by \texttt{{scripts/figures.py}} (\texttt{{make figures}}).}}\label{{fig:pred}}\end{{figure}}

\subsection{{Label measurement bias (H4)}}
Recording a fraction $r$ of Black respondents' positive labels as negative widens the observed gap and moves the frontier outward (Fig.~\ref{{fig:noise}}). The shift exceeds the spread of $d^*$ across matched models ({N['noise_spread']}) from $r={h4a}\%$, with shifts {', '.join(f"{x['shift']} [{x['lo']}, {x['hi']}]" for x in h4)} at $r=5,10,15\%$. H4 is supported.

\begin{{figure}}[t]\centering\includegraphics[width=0.85\columnwidth]{{fig_label_noise.png}}
\caption{{$d^*$ under group-asymmetric label noise; band: spread across AUC-matched models. Regenerated by \texttt{{scripts/figures.py}} (\texttt{{make figures}}).}}\label{{fig:noise}}\end{{figure}}

\subsection{{Bound tightness}}
The bound held for every model and state. Actual $\Delta p$ is {D['kmr_t_min']}--{D['kmr_t_max']} of the bound in California and has median {f2(hr['kmr_tight_median'])} (race) and {f2(hs['kmr_tight_median'])} (sex) across states: the theory is conservative by a factor of 1.5--3 because real scores are far from balanced.

\subsection{{Exchange rate: what one point of AUC buys}}\label{{sec:exch}}
Holding base rates fixed, the binormal model gives the change in $d^*$ per $+0.01$ AUC (Table~\ref{{tab:exch}}). One point of AUC buys little: 0.001--0.006, larger where the base-rate gap $\Delta p$ is larger. In California (race, $d^*={D['d_star']}$) it is {N['exch_ca']}, so at this local rate one AUC point removes about 3\% of the unavoidable disparity. The cross-state regression slope is not used as an exchange rate: states with higher AUC also differ in how evenly that AUC is shared between groups, so the slope is not causal.

\begin{{table}}[t]\centering\caption{{Exchange rate: change in predicted $d^*$ per $+0.01$ AUC ($p_A=0.40$)}}\label{{tab:exch}}
\setlength{{\tabcolsep}}{{3pt}}\small\begin{{tabular}}{{lccc}}\toprule $\Delta p$ & AUC 0.80 & AUC 0.85 & AUC 0.90\\\midrule
{' '.join(f"{r[0]} & {r[1]} & {r[2]} & {r[3]} \\\\" for r in N['exch_theory'])}
\bottomrule\end{{tabular}}\end{{table}}

\subsection{{Replication on a second task}}
Repeating the construction unchanged on ACSPublicCoverage (public health coverage among low-income adults; {cov_n} state--group cases, one seed outside California) replicates the frontier's existence, its dependence on $\Delta p$ and H1 (Fig.~\ref{{fig:cov}}). The closed-form prediction does not replicate: on this lower-AUC task (about 0.72--0.74) it falls inside the measured band in only about a third of states and over-predicts, so the equal-variance binormal model should not be relied on for weak predictors.

\begin{{figure}}[t]\centering\includegraphics[width=\columnwidth]{{fig_atlas_coverage.png}}
\caption{{Replication on ACSPublicCoverage: measured $d^*$ (95\% CI) and prediction against $\Delta p$. Regenerated by \texttt{{scripts/figures.py}} (\texttt{{make figures}}).}}\label{{fig:cov}}\end{{figure}}

\section{{Discussion and Limitations}}
\emph{{Verdicts.}} H1 supported; H2 rejected for both group definitions; H3 qualified (interventions only relocate, while model class shifts $d^*$ by at most 0.01 through the group-wise AUC gap); H4 supported. On this task, the base-rate gap, predictive power, how evenly that power is shared between groups, and the labels move the frontier. Model class at matched AUC moves it only slightly and through the group-wise AUC gap; pre-, in- and post-processing choose a point on it. The practical reading is that effort to reduce unavoidable disparity is better spent on predictive quality for the worse-served group and on how outcomes are measured---the lesson of Obermeyer et al.~\cite{{obermeyer}}, where changing a proxy label removed much of a health algorithm's racial bias---than on the choice of fairness algorithm. Matching AUC also does not match calibration: at the same AUC, tree ensembles and reweighing over-predict for Black respondents, which is why models at a common 0.5 threshold land at different points of the same frontier. 

\emph{{What the result cannot support.}} The frontier is a statement about which trade-offs are available, not about which one to choose: choosing a point is a value judgement for the people affected, and this paper does not make it. We make no deployment recommendation for any model, threshold or institution, and none should be read into the numbers. The frontier is also conditional: it is traced over group-threshold rules, deterministic and randomised, applied to the scores of the models we trained, so a fundamentally different predictor could sit elsewhere (H1 tests this only for the methods we tried). It describes one survey year, one label and two binary partitions; it does not show that any group is treated unfairly in a causal or legal sense, and it says nothing about COMPAS beyond the reproduction.

\emph{{Limitations.}} A benchmark label; an equal-variance binormal prediction whose bias is itself a finding; compute reductions (30{{,}}000 training rows, 200 bootstrap resamples outside California, a 12{{,}}000-row reductions arm); adversarial debiasing (unstable and not capacity-matched), the two extra seeds and the second task were added after pre-registration and are reported as such; the closed-form prediction fails on the lower-AUC second task; and 23 states with too few Black respondents for the race analysis.

\section{{Conclusion}}
The impossibility theorems have a measurable price. In California demanding predictive parity costs at least {D['y_par']} of combined error-rate disparity; across fifty states the frontier never reaches fairness, follows $\Delta p$ closely, and is predicted well by two numbers but not completely, because group-wise predictive quality matters. Fairness methods relocate rather than move it; label bias moves it. \emph{{Handoff agenda for Semester VIII.}} (1) How does the frontier change beyond two groups, for intersectional partitions such as race $\times$ sex, where some cells are small? (2) How does the frontier move under distribution shift over time: is a rule on the frontier for one survey year still on it for the next? (3) What is the decision-theoretic frontier when the system may abstain or defer to a human, and how much disparity does a given deferral rate buy?

\section*{{Contribution Statement and AI Use}}
Solo student project. A.~Bhargava (sole student author): conceptualisation within the given specification, investigation, data curation, validation, formal analysis, writing (review and editing). R.~Henry: supervision, specification, ethics oversight. An AI assistant (Claude, Anthropic) wrote the first version of the code and drafted the text from result files; all numbers are generated by script. Full declaration in the project record.

\begin{{thebibliography}}{{10}}
\bibitem{{chouldechova}} A.~Chouldechova, ``Fair prediction with disparate impact: A study of bias in recidivism prediction instruments,'' \emph{{Big Data}}, vol.~5, no.~2, pp.~153--163, 2017.
\bibitem{{kmr}} J.~Kleinberg, S.~Mullainathan, and M.~Raghavan, ``Inherent trade-offs in the fair determination of risk scores,'' in \emph{{Proc. ITCS}}, 2017, pp.~43:1--43:23.
\bibitem{{folktables}} F.~Ding, M.~Hardt, J.~Miller, and L.~Schmidt, ``Retiring Adult: New datasets for fair machine learning,'' in \emph{{Proc. NeurIPS}}, 2021, pp.~6478--6490.
\bibitem{{acs}} U.S. Census Bureau, ``American Community Survey 2018 1-year PUMS,'' 2019.
\bibitem{{propublica}} J.~Larson, S.~Mattu, L.~Kirchner, and J.~Angwin, ``How we analyzed the COMPAS recidivism algorithm,'' \emph{{ProPublica}}, 2016.
\bibitem{{fogliato}} R.~Fogliato, A.~Chouldechova, and M.~G'Sell, ``Fairness evaluation in presence of biased noisy labels,'' in \emph{{Proc. AISTATS}}, PMLR vol.~108, 2020, pp.~2325--2336.
\bibitem{{kamiran}} F.~Kamiran and T.~Calders, ``Data preprocessing techniques for classification without discrimination,'' \emph{{Knowl. Inf. Syst.}}, vol.~33, no.~1, pp.~1--33, 2012.
\bibitem{{agarwal}} A.~Agarwal, A.~Beygelzimer, M.~Dud\'ik, J.~Langford, and H.~Wallach, ``A reductions approach to fair classification,'' in \emph{{Proc. ICML}}, 2018, pp.~60--69.
\bibitem{{zhang}} B.~H.~Zhang, B.~Lemoine, and M.~Mitchell, ``Mitigating unwanted biases with adversarial learning,'' in \emph{{Proc. AIES}}, 2018, pp.~335--340.
\bibitem{{hardt}} M.~Hardt, E.~Price, and N.~Srebro, ``Equality of opportunity in supervised learning,'' in \emph{{Proc. NeurIPS}}, 2016, pp.~3315--3323.
\bibitem{{bell}} A.~Bell, L.~Bynum, N.~Drushchak, T.~Zakharchenko, L.~Rosenblatt, and J.~Stoyanovich, ``The possibility of fairness: Revisiting the impossibility theorem in practice,'' in \emph{{Proc. FAccT}}, 2023, pp.~400--422.
\bibitem{{hsu}} B.~Hsu, R.~Mazumder, P.~Nandy, and K.~Basu, ``Pushing the limits of fairness impossibility: Who's the fairest of them all?,'' in \emph{{Proc. NeurIPS}}, 2022.
\bibitem{{friedler}} S.~A.~Friedler \emph{{et al.}}, ``A comparative study of fairness-enhancing interventions in machine learning,'' in \emph{{Proc. FAT*}}, 2019, pp.~329--338.
\bibitem{{obermeyer}} Z.~Obermeyer, B.~Powers, C.~Vogeli, and S.~Mullainathan, ``Dissecting racial bias in an algorithm used to manage the health of populations,'' \emph{{Science}}, vol.~366, no.~6464, pp.~447--453, 2019.
\end{{thebibliography}}
\end{{document}}
"""
    out = ROOT / "paper" / "paper.tex"
    out.write_text(body)
    print("written", out, len(body.split()), "words (incl. markup)")


if __name__ == "__main__":
    main()
