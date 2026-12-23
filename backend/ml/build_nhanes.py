"""
Download NHANES (US CDC) cycles 2009-2018 and build data/nhanes_cancer.csv.

Source: National Health and Nutrition Examination Survey, CDC / NCHS
        https://wwwn.cdc.gov/nchs/nhanes/  (public-use files, no login needed)
Files per cycle (suffix F=2009-10, G=2011-12, H=2013-14, I=2015-16, J=2017-18):
        DEMO (age, sex, race, education, income, marital), BMX (BMI, waist, height, weight),
        BPX (blood pressure, pulse), SMQ (smoking), ALQ (alcohol), PAQ (activity),
        MCQ (medical conditions, cancer history/type), DIQ (diabetes), DPQ (PHQ-9 depression items),
        TCHOL, HDL, GHB, CBC, BIOPRO (lab results)
Adults (age >= 20) only. Raw columns are kept; mapping to model features is done in train_risk_model.py / train_nhanes.py.
"""
import os
import urllib.request
import tempfile
import pandas as pd

BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public"
CYCLES = {"F": 2009, "G": 2011, "H": 2013, "I": 2015, "J": 2017}
FILES = {
    "DEMO": ["RIDAGEYR", "RIAGENDR", "RIDRETH1", "DMDEDUC2", "INDFMPIR", "DMDMARTL"],
    "BMX": ["BMXBMI", "BMXWAIST", "BMXHT", "BMXWT"],
    "BPX": ["BPXSY1", "BPXDI1", "BPXPLS"],
    "SMQ": ["SMQ020", "SMQ040"],
    "ALQ": ["ALQ130"],
    "PAQ": ["PAQ605", "PAQ620", "PAQ650", "PAQ665"],
    "MCQ": ["MCQ220", "MCQ230A", "MCQ160B", "MCQ160C", "MCQ160D", "MCQ160E", "MCQ160F", "MCQ160P"],
    "DIQ": ["DIQ010"],
    "DPQ": ["DPQ040"],
    "TCHOL": ["LBXTC"],
    "HDL": ["LBDHDD"],
    "GHB": ["LBXGH"],
    "CBC": ["LBXWBCSI", "LBXHGB", "LBXPLTSI", "LBXMCVSI"],
    "BIOPRO": ["LBXSCR", "LBXSAL", "LBXSGTSI", "LBXSATSI", "LBXSTP", "LBXSUA", "LBXSGL"],
}

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "nhanes_cancer.csv")


def fetch(tmp, name, letter, year):
    path = os.path.join(tmp, f"{name}_{letter}.xpt")
    urllib.request.urlretrieve(f"{BASE}/{year}/DataFiles/{name}_{letter}.xpt", path)
    return pd.read_sas(path)


def main():
    frames = []
    with tempfile.TemporaryDirectory() as tmp:
        for letter, year in CYCLES.items():
            df = None
            for name, cols in FILES.items():
                t = fetch(tmp, name, letter, year)
                keep = ["SEQN"] + [c for c in cols if c in t.columns]
                df = t[keep] if df is None else df.merge(t[keep], on="SEQN", how="left")
            df["cycle"] = letter
            frames.append(df)
            print(f"cycle {letter}: {len(df)} participants")
    all_ = pd.concat(frames, ignore_index=True)
    adults = all_[all_["RIDAGEYR"] >= 20].reset_index(drop=True)
    adults.to_csv(OUT, index=False)
    print(f"saved {len(adults)} adults to {OUT}")


if __name__ == "__main__":
    main()
