# MediSense — AI Healthcare Assistant

A full-stack AI-powered healthcare assistant with a focus on oncology, with a cancer-risk estimate trained on real CDC NHANES data. Built with **FastAPI** + **React** + **PostgreSQL** + **Google Gemini AI** + **scikit-learn ML**.

🔗 **Live Demo:** [https://divyansh-omega.vercel.app](https://divyansh-omega.vercel.app)

---

## Features

### AI-Powered Health Modules (Google Gemini)
- **Symptom Triage** — AI recommends specialists and urgency levels with oncology red-flag awareness
- **Report Simplifier** — Translates complex lab/biopsy reports into plain English
- **Diet Plan Generator** — Personalized 3-day meal plans for chemotherapy, post-surgery, and general recovery
- **Drug Interaction Checker** — Checks medication interactions with focus on chemo/OTC combinations
- **OTC & First Aid** — Recommends OTC meds and home remedies with cancer-patient safety warnings
- **Consultation History** — Browse all past AI consultations

### Cancer Risk Estimate (Custom ML Model)
- **Risk estimate** — Estimates how likely an adult with your answers is to report a history of cancer, from 8 inputs (age, sex, BMI, smoking, alcohol, physical activity, chronic disease, fatigue)
- **Trained on 5,000 real adults** from the US CDC NHANES survey (see below). It does **not** detect cancer and does not use symptoms.

> ⚠️ **Disclaimer:** All AI outputs include medical disclaimers. This tool is NOT a substitute for professional medical advice.

---

## Cancer Risk — ML Model Details

### Data (all real, nothing generated)
- **Source:** [CDC NHANES](https://wwwn.cdc.gov/nchs/nhanes/) 2009-2018 public-use files (five 2-year cycles), adults aged 20+ (28,835 people). Downloaded by `backend/ml/build_nhanes.py`.
- **Label:** self-reported "ever told you had cancer" with a supported cancer type (breast, cervical, colorectal, lung, prostate, skin, stomach, liver) = 1; reported no cancer = 0.
- **Sample:** all 2,085 mappable cancer cases + 2,915 randomly sampled no-cancer adults = **5,000 rows** (42% cancer; about 7.4% of NHANES adults are cases). Scores shown in the app are rescaled to the population rate (logit prior-shift).
- **Missing values** stay missing (not imputed with random numbers).

### Algorithm
- `HistGradientBoostingClassifier` (scikit-learn), binary. Hyper-parameters tuned with 5-fold cross-validation on the training rows only.

### Results (20% held-out test set = 1,000 people; `backend/ml/data/risk_model_metrics.json`)
| Model | Test accuracy | AUC | Majority baseline |
|---|---|---|---|
| Served model, 8 fields | **75.6%** (5-fold CV 73.0%) | 0.826 | 58.3% |
| Study model, 32 real NHANES fields (`train_nhanes.py`) | 76.5% (CV 74.8%) | 0.850 | 58.3% |

Across 20 random 80/20 splits (settings fixed) accuracy averaged 73.2% (range 70.8-74.7%), so quote about 73%.

**Honest limits:** age alone gets about 76% accuracy, so the model is mostly an age model. Labels are self-reported history from survivors, so lifestyle values may reflect life after diagnosis. NHANES has no symptoms and no cancer stage, so **cancer type (about 54% among cancer cases) and stage cannot be learned from it and were removed from the app**.

### Input Features (8)
`age`, `gender`, `bmi`, `smoking`, `alcohol`, `physical_activity`, `chronic_disease`, `fatigue`

---

## Tech Stack

| Layer      | Technology                                      |
|------------|------------------------------------------------|
| Frontend   | React 18, Vite, Tailwind CSS, React Router, Axios, Lucide Icons |
| Backend    | Python 3.10+, FastAPI, Pydantic, SQLAlchemy, Uvicorn |
| ML Model   | scikit-learn (GradientBoosting + RandomForest), pandas, numpy, pickle |
| Database   | PostgreSQL (Neon serverless)                    |
| AI         | Google Gemini API (gemini-2.5-flash)            |
| Deployment | Vercel (frontend + serverless Python backend)   |

---

## Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **PostgreSQL** running locally
- **Google Gemini API Key** — get one at [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)

---

## Setup

### 1. Database

```bash
createdb medisense
```

### 2. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env → set DATABASE_URL, SECRET_KEY, GEMINI_API_KEY

uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: [http://localhost:5173](http://localhost:5173)

### 4. Train Cancer Risk Model (dependencies are in `backend/requirements.txt`)

```bash
cd backend
source venv/bin/activate
python ml/build_nhanes.py       # downloads CDC NHANES, writes ml/data/nhanes_cancer.csv
python ml/train_risk_model.py   # writes ml/nhanes_risk_model.pkl (also copy it to api/ for Vercel)
python ml/train_nhanes.py       # optional: 32-field study incl. type and (synthetic) stage tasks
```


---

## API Endpoints

| Method | Endpoint                    | Auth | Description                        |
|--------|----------------------------|------|------------------------------------|
| POST   | `/api/v1/auth/register`    | No   | Create new user account            |
| POST   | `/api/v1/auth/login`       | No   | Login, returns JWT token           |
| GET    | `/api/v1/auth/me`          | Yes  | Get current user info              |
| GET    | `/api/v1/profile/`         | Yes  | Get medical profile                |
| PUT    | `/api/v1/profile/`         | Yes  | Update medical profile             |
| POST   | `/api/v1/symptom-triage`   | Yes  | AI symptom analysis                |
| POST   | `/api/v1/simplify-report`  | Yes  | AI report simplification           |
| POST   | `/api/v1/diet-generator`   | Yes  | AI diet plan generation            |
| POST   | `/api/v1/drug-interaction` | Yes  | AI drug interaction check          |
| POST   | `/api/v1/otc-first-aid`    | Yes  | AI OTC recommendations             |
| POST   | `/api/v1/cancer-risk`      | Yes  | ML cancer risk estimate (8 inputs) |
| GET    | `/api/v1/history/`         | Yes  | Get consultation history           |

---

## Project Structure

```
medisense/
├── api/                    # Vercel serverless backend
│   ├── _app.py             # Consolidated backend for Vercel
│   ├── index.py            # Entry point
│   └── requirements.txt
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI app
│   │   ├── config.py       # Settings
│   │   ├── database.py     # SQLAlchemy
│   │   ├── models.py       # DB models
│   │   ├── schemas.py      # Pydantic schemas
│   │   ├── auth.py         # JWT auth
│   │   ├── ai_service.py   # Gemini AI wrapper
│   │   └── routes/
│   │       ├── auth.py
│   │       ├── profile.py
│   │       ├── ai_modules.py
│   │       ├── cancer_risk.py
│   │       └── health_logs.py
│   ├── ml/
│   │   ├── build_nhanes.py      # Download CDC NHANES -> CSV
│   │   ├── train_risk_model.py  # Trains the served 8-field model
│   │   ├── train_nhanes.py      # 32-field study (yes/no, type, stage)
│   │   └── data/                # NHANES CSV + metrics JSON
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── context/AuthContext.jsx
│   │   ├── components/
│   │   │   ├── Layout.jsx
│   │   │   ├── Disclaimer.jsx
│   │   │   └── Spinner.jsx
│   │   └── pages/
│   │       ├── Login.jsx
│   │       ├── Register.jsx
│   │       ├── Dashboard.jsx
│   │       ├── SymptomTriage.jsx
│   │       ├── ReportSimplifier.jsx
│   │       ├── DietPlan.jsx
│   │       ├── DrugChecker.jsx
│   │       ├── OTCFirstAid.jsx
│   │       ├── CancerRisk.jsx
│   │       └── History.jsx
│   └── package.json
├── vercel.json
└── README.md
```
