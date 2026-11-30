# Pre-registered analysis plan (Annexure E)

Committed before the development-state models were fitted on ACS data and before the multi-state sweep was run. All values live in `src/frontier/config.py`. Any later change is logged in `docs/deviations.md`.

## Data
- Task: folktables **ACSIncome**, 2018 ACS 1-Year person survey. Label: total personal income > $50,000.
- States: all 50 states. DC is not offered by folktables' state list, and Puerto Rico is excluded.
- Development state: **CA**. It was chosen because it has the largest sample. The other 49 states are held out and are not looked at until the pipeline is frozen.
- Group definitions: `race`, which is RAC1P = 1 (White alone) vs RAC1P = 2 (Black or African American alone); and `sex`, which is SEX = 1 vs SEX = 2. Both are administrative categories (see the report's limitations).
- Splits: 50/20/30 train/validation/test, stratified on group × label, fixed per seed. Training capped at 30,000 rows and test at 60,000 rows per state (see compute.md).
- A state × group-definition is **excluded** if group B has fewer than 300 test rows. Exclusions are logged in `results/run_registry.csv` and never deleted.

## Model zoo and AUC matching
- Score models: L1 logistic regression, LightGBM, random forest, MLP, and L1 logistic regression with Kamiran–Calders reweighing.
- Target AUC = (lowest full-capacity validation AUC across the zoo) − 0.002.
- Each model's capacity knob is bisected on the **validation** split until |val AUC − target| ≤ **0.005**. Models that cannot be matched are reported as unmatched and are left out of the frontier comparisons. The tolerance is never relaxed.
- Interventions evaluated as operating points against the matched frontier: exponentiated-gradient reductions (equalized odds and demographic parity; base learner = the matched logistic regression), and a post-processing threshold optimiser (equalized odds, fitted on validation).

## Frontier
- Disparity space: x = |ΔPPV|, y = |ΔFPR| + |ΔFNR|.
- Rules per group: 200 deterministic quantile thresholds and 200 randomised rules on the ROC convex hull. All pairs (t_A, t_B) are considered.
- Admissible rules: accuracy within 0.02 of the best admissible rule, and ≥ 2% predicted positive in each group.
- Summary statistic: d* = distance from the frontier to the origin. Secondary: the least error-rate gap with |ΔPPV| ≤ 0.02.
- Uncertainty: stratified (group × label) paired bootstrap of the test split, with 1000 resamples on the development state and 200 in the sweep. Seeds: 5 on the development state, 3 in the sweep.

## Tests (criteria fixed in advance)
| Hypothesis | Test | Criterion |
|---|---|---|
| H1 | Each model's deployed point (threshold 0.5), and each intervention's point, is compared against the frontier built from the *other* matched models at the same \|ΔPPV\| and *at least the same accuracy* | "Inside" only if below the 2.5th bootstrap percentile |
| H2 | WLS regression of d* on Δp, AUC and Δp×AUC; F-test for added terms (AUC gap between groups, log n_B, p_A); matched pairs (\|ΔΔp\| < 0.01, \|ΔAUC\| < 0.005) | Omitted-structure p < 0.05 rejects H2 |
| Predicted vs measured | Equal-variance binormal prediction from (p_A, p_B, AUC_A, AUC_B) | Coverage rate of the measured 95% band |
| H3 | Paired bootstrap difference in d* vs logistic regression | 95% CI excluding 0 counts as a frontier shift |
| H4 | Under-record r ∈ {5, 10, 15}% of group-B positives; compare the d* shift with the spread of d* across matched models | Shift CI above the modelling spread |

Every computed metric is reported, including the ones that do not move.
