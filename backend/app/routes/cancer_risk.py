import os
import pickle
import numpy as np
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, HealthLog
from app.schemas import CancerRiskInput
from app.auth import get_current_user

router = APIRouter(prefix="/api/v1", tags=["Cancer Risk Assessment"])

_MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "ml", "nhanes_risk_model.pkl")
_bundle = None


def _get_model():
    global _bundle
    if _bundle is None:
        with open(os.path.abspath(_MODEL_PATH), "rb") as f:
            _bundle = pickle.load(f)
    return _bundle


GUIDANCE = [
    "Age is the strongest factor in this estimate; screening needs differ by age and sex, so ask your doctor which screenings apply to you.",
    "Not smoking, limiting alcohol, staying active and keeping a healthy weight are linked to lower cancer risk.",
    "This score cannot detect cancer. If you have new symptoms (a lump, unexplained weight loss, blood in stool or urine, a persistent cough), see a doctor.",
]

DISCLAIMER = (
    "This is a statistical estimate from a model trained on 5,000 adults from the US CDC NHANES survey (2009-2018). "
    "It estimates how likely an adult with your answers is to report a history of cancer, using survey data; "
    "it does not diagnose cancer or predict your personal future risk. Consult a qualified physician."
)


def predict_risk(payload: CancerRiskInput) -> dict:
    b = _get_model()
    x = np.array([[
        payload.age, payload.gender,
        np.nan if payload.bmi is None else payload.bmi,
        payload.smoking, payload.alcohol, payload.physical_activity,
        payload.chronic_disease,
        np.nan if payload.fatigue is None else payload.fatigue,
    ]], dtype=float)
    p = float(np.clip(b["model"].predict_proba(x)[0, 1], 1e-6, 1 - 1e-6))
    logit = lambda v: np.log(v / (1 - v))
    pop = 1 / (1 + np.exp(-(logit(p) + logit(b["prevalence"]) - logit(b["sample_share"]))))
    score = round(float(pop) * 100, 1)
    band = "high" if score >= b["bands"]["high"] else "moderate" if score >= b["bands"]["moderate"] else "low"
    m = b["metrics"]
    return {
        "risk_score": score,
        "risk_band": band,
        "baseline_rate": round(b["prevalence"] * 100, 1),
        "model_info": {
            "data": b["source"],
            "training_rows": m["rows"],
            "test_accuracy": round(m["test_accuracy"] * 100, 1),
            "auc": m["auc"],
            "majority_baseline": round(m["majority_baseline"] * 100, 1),
            "bands": b["bands"],
        },
        "guidance": GUIDANCE,
        "disclaimer": DISCLAIMER,
    }


@router.post("/cancer-risk")
def cancer_risk_assessment(
    payload: CancerRiskInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = predict_risk(payload)
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Risk model unavailable")

    inputs = payload.model_dump()
    summary = f"age={payload.age}, gender={'M' if payload.gender else 'F'}, bmi={payload.bmi}"
    db.add(HealthLog(user_id=current_user.id, module_used="CANCER_RISK", user_input=summary,
                     ai_response={**result, "inputs": inputs}))
    db.commit()
    return result
