"""
Train and evaluate MediSense models on REAL NHANES 2009-2018 data only (CDC / NCHS).

Prerequisite: python build_nhanes.py   (downloads NHANES, writes data/nhanes_cancer.csv)

Sample : all adults whose first cancer maps to a supported type + randomly sampled adults with
         no cancer, to a total of 5,000 rows (seed 42). Class balance is therefore NOT the
         natural population balance (about 10% report cancer).
Features: 32 real NHANES fields (survey, exam, lab). Missing values are left missing (NaN).
Split  : 80/20, stratified on cancer type, random_state=42. Hyper-parameters are chosen by 5-fold
         cross-validation on the training rows only; the test rows are used once for reporting.
Tasks  : (1) cancer yes/no   (2) cancer type   (3) stage
         NHANES has NO stage, so (3) uses a symptom/age formula
         (SYNTHETIC labels). It is reported only to show it is not meaningful here.
Output : prints all metrics and writes data/nhanes_metrics.json
"""
import json
import os
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score, classification_report)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split

SEED = 42
TOTAL = 5000
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "nhanes_cancer.csv")
np.random.seed(SEED)

NH_CANCER = {14: "Breast Cancer", 15: "Cervical Cancer", 16: "Colorectal Cancer", 31: "Colorectal Cancer",
             23: "Lung Cancer", 30: "Prostate Cancer", 25: "Skin Cancer", 32: "Skin Cancer",
             33: "Skin Cancer", 35: "Stomach Cancer", 22: "Liver Cancer"}

raw = pd.read_csv(DATA)
case = (raw["MCQ220"] == 1) & raw["MCQ230A"].isin(NH_CANCER.keys())
ctrl = raw["MCQ220"] == 2
print(f"NHANES adults: {len(raw)} | mappable cancer cases: {int(case.sum())} | no-cancer: {int(ctrl.sum())}")
r = pd.concat([raw[case], raw[ctrl].sample(n=TOTAL - int(case.sum()), random_state=SEED)], ignore_index=True)

f = pd.DataFrame()
f["age"] = r["RIDAGEYR"]
f["sex_male"] = (r["RIAGENDR"] == 1).astype(int)
f["bmi"] = r["BMXBMI"]
cur = (r["SMQ020"] == 1) & r["SMQ040"].isin([1, 2])
frm = (r["SMQ020"] == 1) & (r["SMQ040"] == 3)
f["smoking"] = np.select([r["SMQ020"] == 2, frm, cur], [0, 1, 2], default=np.nan)
d = r["ALQ130"]
f["alcohol"] = np.where(d.isna(), 0, np.where(d >= 77, np.nan, np.where(d <= 2, 1, 2)))
vig = (r["PAQ605"] == 1) | (r["PAQ650"] == 1)
mod = (r["PAQ620"] == 1) | (r["PAQ665"] == 1)
f["physical_activity"] = np.where(vig, 2, np.where(mod, 1, 0))
chronic = ["MCQ160B", "MCQ160C", "MCQ160D", "MCQ160E", "MCQ160F"]
f["chronic_disease"] = ((r[chronic] == 1).any(axis=1) | (r["DIQ010"] == 1)).astype(int)
t = r["DPQ040"]
f["fatigue"] = np.where(t.isna() | (t > 3), np.nan, (t >= 2).astype(float))
EXTRA = ["RIDRETH1", "DMDEDUC2", "INDFMPIR", "DMDMARTL", "BMXWAIST", "BMXHT", "BMXWT", "BPXSY1", "BPXDI1",
         "BPXPLS", "LBXTC", "LBDHDD", "LBXGH", "LBXWBCSI", "LBXHGB", "LBXPLTSI", "LBXMCVSI", "LBXSCR",
         "LBXSAL", "LBXSGTSI", "LBXSATSI", "LBXSTP", "LBXSUA", "LBXSGL"]
for c in EXTRA:
    f[c] = r[c].values
f["DMDEDUC2"] = f["DMDEDUC2"].where(f["DMDEDUC2"] < 7)
print(f"rows={len(f)} features={f.shape[1]}")

cancer_type = np.where(r["MCQ220"] == 1, r["MCQ230A"].map(NH_CANCER), "Low Risk")
y_bin = (cancer_type != "Low Risk").astype(int)
X = f.values
idx_tr, idx_te = train_test_split(np.arange(len(f)), test_size=0.2, random_state=SEED, stratify=cancer_type)
print(f"train={len(idx_tr)} test={len(idx_te)}")

GRID = {"learning_rate": [0.02, 0.05, 0.1], "max_depth": [2, 3, 4, 6], "max_iter": [100, 200, 400],
        "l2_regularization": [0, 1, 10], "min_samples_leaf": [10, 20, 50]}


def tune(y, n_iter):
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    s = RandomizedSearchCV(HistGradientBoostingClassifier(random_state=SEED), GRID, n_iter=n_iter, cv=cv,
                           scoring="accuracy", random_state=SEED).fit(X[idx_tr], y[idx_tr])
    return s


results = {"rows": len(f), "features": int(f.shape[1]), "train_rows": len(idx_tr), "test_rows": len(idx_te)}

print("\n=== (1) Cancer yes/no ===")
s = tune(y_bin, 20)
p = s.predict(X[idx_te]); pr = s.predict_proba(X[idx_te])[:, 1]; yt = y_bin[idx_te]
base = max(yt.mean(), 1 - yt.mean())
results["yes_no"] = {"best_params": s.best_params_, "cv_accuracy": round(s.best_score_, 4),
                     "test_accuracy": round(accuracy_score(yt, p), 4), "majority_baseline": round(base, 4),
                     "balanced_accuracy": round(balanced_accuracy_score(yt, p), 4),
                     "recall": round(recall_score(yt, p), 4), "precision": round(precision_score(yt, p), 4),
                     "auc": round(roc_auc_score(yt, pr), 4)}
print(results["yes_no"])
age_only = HistGradientBoostingClassifier(max_depth=2, random_state=SEED).fit(X[idx_tr][:, [0]], y_bin[idx_tr])
results["yes_no"]["age_only_test_accuracy"] = round(accuracy_score(yt, age_only.predict(X[idx_te][:, [0]])), 4)
print("age-only accuracy:", results["yes_no"]["age_only_test_accuracy"])

print("\n=== (2) Cancer type (9 classes) ===")
s = tune(cancer_type, 12)
p = s.predict(X[idx_te]); yt = cancer_type[idx_te]
base = pd.Series(yt).value_counts(normalize=True).max()
results["type"] = {"best_params": s.best_params_, "cv_accuracy": round(s.best_score_, 4),
                   "test_accuracy": round(accuracy_score(yt, p), 4), "majority_baseline": round(base, 4),
                   "balanced_accuracy": round(balanced_accuracy_score(yt, p), 4),
                   "macro_f1": round(f1_score(yt, p, average="macro"), 4)}
print(results["type"])
print(classification_report(yt, p, zero_division=0))

print("=== (3) Stage (SYNTHETIC labels; NHANES has no stage) ===")
sym = ["fatigue"]  # only symptom field NHANES has; other symptom fields do not exist in NHANES


def stage(i):
    if cancer_type[i] == "Low Risk":
        return "Stage I"
    sev = float(np.nan_to_num(f["fatigue"].iloc[i]))
    score = sev * 0.6 + max(0, f["age"].iloc[i] - 40) / 45.0 * 0.25 + np.random.normal(0, 0.25)
    return "Stage I" if score < 0.7 else "Stage II" if score < 1.4 else "Stage III" if score < 2.2 else "Stage IV"


stg = np.array([stage(i) for i in range(len(f))])
print("stage label distribution:", pd.Series(stg).value_counts().to_dict())
rf = RandomForestClassifier(n_estimators=150, max_depth=8, random_state=SEED).fit(
    np.nan_to_num(X[idx_tr], nan=-1), stg[idx_tr])
p = rf.predict(np.nan_to_num(X[idx_te], nan=-1)); yt = stg[idx_te]
results["stage_synthetic"] = {"label_distribution": pd.Series(stg).value_counts().to_dict(),
                              "test_accuracy": round(accuracy_score(yt, p), 4),
                              "majority_baseline": round(pd.Series(yt).value_counts(normalize=True).max(), 4)}
print(results["stage_synthetic"])

with open(os.path.join(HERE, "data", "nhanes_metrics.json"), "w") as fh:
    json.dump(results, fh, indent=2, default=str)
print("\nsaved data/nhanes_metrics.json")
