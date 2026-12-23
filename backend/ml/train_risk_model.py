"""
Train the model SERVED by MediSense: cancer-history risk from 8 form-friendly fields, on REAL NHANES data.

Prerequisite: python build_nhanes.py   (writes data/nhanes_cancer.csv from CDC NHANES 2009-2018)

Target  : 1 = adult reports a first cancer of a supported type (breast, cervical, colorectal, lung,
          prostate, skin, stomach, liver); 0 = adult reports no cancer.
Sample  : all mappable cancer cases + random no-cancer adults, 5,000 rows total (seed 42).
Features: age, sex, BMI, smoking, alcohol, physical activity, chronic disease, fatigue (see FEATURES).
          Missing values stay missing (HistGradientBoosting handles NaN natively).
Split   : 80/20 stratified, random_state=42. Hyper-parameters chosen by 5-fold CV on training rows only.
Scoring : the sample is ~42% cancer but only ~7% of NHANES adults have a mappable cancer, so the raw
          probability is rescaled to population prevalence (prior-shift / logit correction):
              logit(p_pop) = logit(p_sample) + logit(prevalence) - logit(sample_share)
Output  : nhanes_risk_model.pkl (+ data/risk_model_metrics.json)
"""
import json
import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split

SEED = 42
TOTAL = 5000
HERE = os.path.dirname(os.path.abspath(__file__))
FEATURES = ["age", "gender", "bmi", "smoking", "alcohol", "physical_activity", "chronic_disease", "fatigue"]
SUPPORTED = {14, 15, 16, 31, 23, 30, 25, 32, 33, 35, 22}
BANDS = {"moderate": 10.0, "high": 25.0}

raw = pd.read_csv(os.path.join(HERE, "data", "nhanes_cancer.csv"))
case = (raw["MCQ220"] == 1) & raw["MCQ230A"].isin(SUPPORTED)
ctrl = raw["MCQ220"] == 2
prevalence = case.sum() / (case.sum() + ctrl.sum())
r = pd.concat([raw[case], raw[ctrl].sample(n=TOTAL - int(case.sum()), random_state=SEED)], ignore_index=True)

f = pd.DataFrame()
f["age"] = r["RIDAGEYR"]
f["gender"] = (r["RIAGENDR"] == 1).astype(int)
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
f = f[FEATURES]
y = (r["MCQ220"] == 1).astype(int).values
sample_share = y.mean()
X = f.values

Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=SEED, stratify=y)
print(f"rows={len(f)} train={len(Xtr)} test={len(Xte)} cancer share={sample_share:.3f} population prevalence={prevalence:.3f}")

GRID = {"learning_rate": [0.02, 0.05, 0.1], "max_depth": [2, 3, 4, 6], "max_iter": [100, 200, 400],
        "l2_regularization": [0, 1, 10], "min_samples_leaf": [10, 20, 50]}
search = RandomizedSearchCV(HistGradientBoostingClassifier(random_state=SEED), GRID, n_iter=20,
                            cv=StratifiedKFold(5, shuffle=True, random_state=SEED), scoring="accuracy",
                            random_state=SEED).fit(Xtr, ytr)
model = search.best_estimator_
pred = model.predict(Xte)
proba = model.predict_proba(Xte)[:, 1]
baseline = max(yte.mean(), 1 - yte.mean())
age_only = HistGradientBoostingClassifier(max_depth=2, random_state=SEED).fit(Xtr[:, [0]], ytr)

metrics = {
    "rows": len(f), "train_rows": len(Xtr), "test_rows": len(Xte), "features": FEATURES,
    "best_params": search.best_params_, "cv_accuracy": round(float(search.best_score_), 4),
    "test_accuracy": round(accuracy_score(yte, pred), 4), "majority_baseline": round(float(baseline), 4),
    "balanced_accuracy": round(balanced_accuracy_score(yte, pred), 4),
    "recall": round(recall_score(yte, pred), 4), "precision": round(precision_score(yte, pred), 4),
    "auc": round(roc_auc_score(yte, proba), 4),
    "age_only_test_accuracy": round(accuracy_score(yte, age_only.predict(Xte[:, [0]])), 4),
    "sample_cancer_share": round(float(sample_share), 4), "population_prevalence": round(float(prevalence), 4),
}
print(json.dumps(metrics, indent=2))

logit = lambda p: np.log(p / (1 - p))
shifted = 1 / (1 + np.exp(-(logit(np.clip(proba, 1e-6, 1 - 1e-6)) + logit(prevalence) - logit(sample_share))))
print("population-scale score on test rows: mean %.1f%%, share >= %.0f%%: %.2f, share >= %.0f%%: %.2f" % (
    shifted.mean() * 100, BANDS["moderate"], (shifted * 100 >= BANDS["moderate"]).mean(),
    BANDS["high"], (shifted * 100 >= BANDS["high"]).mean()))

bundle = {"model": model, "features": FEATURES, "prevalence": float(prevalence), "sample_share": float(sample_share),
          "bands": BANDS, "metrics": metrics,
          "source": "CDC NHANES 2009-2018 (https://wwwn.cdc.gov/nchs/nhanes/), adults 20+"}
with open(os.path.join(HERE, "nhanes_risk_model.pkl"), "wb") as fh:
    pickle.dump(bundle, fh)
with open(os.path.join(HERE, "data", "risk_model_metrics.json"), "w") as fh:
    json.dump(metrics, fh, indent=2, default=str)
print("saved nhanes_risk_model.pkl and data/risk_model_metrics.json")
