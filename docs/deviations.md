# Protocol deviations (logged after the Gate 4 pre-registration tag)

| # | Date (UTC) | Change | Reason | Effect on tests |
|---|---|---|---|---|
| 1 | 2026-12-02 | Exponentiated-gradient (in-processing) arm trained on a random 12,000-row subset of the training split (`EXPGRAD_MAX_TRAIN`) | One reductions fit took 47 s versus ~2 s for one zoo model; at full size the 225-run sweep would not fit the compute available | The arm keeps the matched base-learner capacity. Less training data can only weaken the method, so an "inside the frontier" verdict would be conservative and a "not inside" verdict should be read with this caveat. Reported in the limitations |
