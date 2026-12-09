"""Independent textbook 2SLS (HC1 and homoskedastic) on sealed Block-A IV families; compares with engine runs.
Requires sealed-suite access. Usage: python -I iv_coverage_replication.py <sealed_root> <out.json>"""
import json, sys, numpy as np, pandas as pd
from scipy import stats
root = sys.argv[1]
import glob, os
WANT = ["IV_STRONG_GAUSS", "IV_HEAVY_T3", "IV_HETEROSKEDASTIC", "IV_MEAS_ERROR_REL03"]
# family -> world code is looked up in the sealed keys (never hard-coded in the public repo)
FAM = {}
for kf in glob.glob(f"{root}/keys/A/*.json"):
    k = json.load(open(kf))
    if k.get("family") in WANT: FAM[k["code"]] = k["family"]
FAM = dict(sorted(FAM.items(), key=lambda kv: WANT.index(kv[1])))
def tsls(d):
    n = len(d); Z = np.column_stack([np.ones(n), d.z.values]); X = np.column_stack([np.ones(n), d.x.values]); y = d.y.values
    Xh = Z @ np.linalg.pinv(Z.T @ Z) @ Z.T @ X; b = np.linalg.solve(Xh.T @ X, Xh.T @ y); e = y - X @ b
    A = np.linalg.inv(Xh.T @ Xh); Vh = A @ (Xh.T * e**2) @ Xh @ A * n / (n - 2); Vu = A * (e @ e) / (n - 2)
    return b[1], np.sqrt(Vh[1, 1]), np.sqrt(Vu[1, 1]), n
out = {}
for code, fam in FAM.items():
    D = pd.read_csv(f"{root}/data/A/{code}.csv.gz"); runs = [json.loads(l) for l in open(f"{root}/runs/A/{code}.jsonl")]
    ch = cu = same = 0; R = 0
    for r, rec in zip(sorted(D.rep.unique()), runs):
        b, sh, su, n = tsls(D[D.rep == r]); q = stats.t.ppf(.975, n - 2); R += 1
        ch += abs(b - .5) <= q * sh; cu += abs(b - .5) <= q * su; same += abs(rec["beta"] - b) < 1e-3
    out[fam] = {"reps": R, "reviewer_2sls_HC1_cov": round(ch / R, 4), "reviewer_2sls_homosk_cov": round(cu / R, 4), "engine_beta_equals_reviewer": round(same / R, 4)}
    print(fam, out[fam])
json.dump(out, open(sys.argv[2], "w"), indent=1)
