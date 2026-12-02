"""Pre-registered analysis settings (see docs/preregistration.md).

Changing any value here after the multi-state sweep has started is a
protocol deviation and must be logged in docs/deviations.md.
"""

# Development state: chosen before any results were looked at.
DEV_STATE = "CA"

# Group definitions analysed (spec 6.2: at least two).
GROUP_DEFS = {
    # name: (column, value for group A, value for group B, label A, label B)
    "race": ("RAC1P", 1, 2, "White", "Black"),
    "sex": ("SEX", 1, 2, "Male", "Female"),
}

# Splits: train / validation / test, stratified on group x label.
SPLIT = (0.5, 0.2, 0.3)

# Rows used for training per state (documented compute reduction, see
# docs/compute.md). Test split is capped separately.
MAX_TRAIN = 30_000
MAX_TEST = 60_000

# In-processing (exponentiated gradient) is ~20x slower than one model fit;
# it is trained on a random subset of the training split (compute reduction,
# docs/compute.md). Its base learner keeps the matched capacity.
EXPGRAD_MAX_TRAIN = 12_000

# AUC matching: every model is tuned on the validation split until its
# validation AUC is within this band of the common target.
AUC_TOL = 0.005

# Frontier construction.
N_THRESH = 200          # deterministic thresholds per group
N_RAND = 200            # randomised (ROC-hull mixture) rules per group
ACC_SLACK = 0.02        # rules must be within 2 accuracy points of the best rule
MIN_SELECTION = 0.02    # each group must have >= 2% predicted positive (PPV defined)
X_GRID_MAX = 0.30       # |dPPV| axis range for frontier curves
X_GRID_N = 61
X_TOL = 0.02            # "predictive parity holds" tolerance for y_at_parity

# Uncertainty.
N_BOOT = 1000           # dev state; reduced in sweep (see docs/compute.md)
N_BOOT_SWEEP = 200
SEEDS = [0, 1, 2, 3, 4]
SEEDS_SWEEP = [0, 1, 2, 3, 4]   # was [0, 1, 2] at pre-registration; deviation 2

# Minimum test rows per group; smaller states are reported but flagged.
MIN_GROUP_TEST = 300

# Label-noise study (H4): fraction of group-B positives recorded as negatives.
NOISE_RATES = [0.0, 0.05, 0.10, 0.15]
