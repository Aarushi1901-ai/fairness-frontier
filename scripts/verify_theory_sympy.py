"""Machine check of the hand derivations in Annexure B (alongside, never
instead of, the longhand proofs).

1. Chouldechova identity  FPR = p/(1-p) * (1-PPV)/PPV * (1-FNR)
2. Corollary: equal PPV and equal FNR with p_A != p_B forces FPR_A != FPR_B
3. KMR calibration identity  p = (x - e) / (1 - s)
4. KMR exact case: two groups, balance, calibration -> s = 1 or p_A = p_B
5. Approximate bound decomposition used in theory.kmr_bound
"""
import sympy as sp


def check(name, expr):
    ok = sp.simplify(expr) == 0
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    assert ok, name
    return ok


def main():
    TP, FP, FN, TN = sp.symbols("TP FP FN TN", positive=True)
    N = TP + FP + FN + TN
    p = (TP + FN) / N
    ppv = TP / (TP + FP)
    fnr = FN / (TP + FN)
    fpr = FP / (FP + TN)
    check("1. Chouldechova identity", fpr - p / (1 - p) * (1 - ppv) / ppv * (1 - fnr))

    pA, pB, PPV, FNR = sp.symbols("p_A p_B PPV FNR", positive=True)
    f = lambda q: q / (1 - q) * (1 - PPV) / PPV * (1 - FNR)
    diff = sp.factor(f(pA) - f(pB))
    print("   FPR_A - FPR_B =", diff)
    check("2. difference vanishes only if p_A = p_B (or PPV=1 / FNR=1)",
          diff - (1 - PPV) * (1 - FNR) * (pA - pB) / (PPV * (1 - pA) * (1 - pB)))

    x, y, e, q = sp.symbols("x y e p", real=True)
    s = y - x
    # calibration in the large: (1-p) x + p y = p + e
    sol = sp.solve(sp.Eq((1 - q) * x + q * y, q + e), q)[0]
    check("3. p = (x - e)/(1 - s)", sol - (x - e) / (1 - s))

    xA, yA, pa, pb = sp.symbols("x y p_A p_B", real=True)
    # exact balance (same x, y in both groups), exact calibration (e = 0)
    eqs = [sp.Eq((1 - pa) * xA + pa * yA, pa), sp.Eq((1 - pb) * xA + pb * yA, pb)]
    sols = sp.solve(eqs, [xA, yA], dict=True)
    print("   balanced + calibrated solutions:", sols)
    # subtracting: (pA - pB)(y - x - 1) = 0  -> pA = pB or s = 1
    check("4. KMR: (p_A - p_B)(1 - s) = 0",
          sp.expand(((1 - pa) * xA + pa * yA - pa) - ((1 - pb) * xA + pb * yA - pb))
          - sp.expand((pa - pb) * (yA - xA - 1)))

    xa, xb, ya, yb, ea, eb = sp.symbols("x_A x_B y_A y_B e_A e_B", real=True)
    sa, sb = ya - xa, yb - xb
    PA = (xa - ea) / (1 - sa)
    PB = (xb - eb) / (1 - sb)
    decomposed = ((xa - ea) - (xb - eb)) / (1 - sa) + PB * (sa - sb) / (1 - sa)
    check("5. p_A - p_B = [(x_A-e_A)-(x_B-e_B)]/(1-s_A) + p_B (s_A-s_B)/(1-s_A)",
          (PA - PB) - decomposed)
    print("All symbolic checks passed.")


if __name__ == "__main__":
    main()
