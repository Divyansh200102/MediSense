from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime


# --- Auth ---
class UserCreate(BaseModel):
    username: str
    email: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Medical Profile ---
class MedicalProfileCreate(BaseModel):
    age: Optional[int] = None
    primary_condition: Optional[str] = ""
    current_treatments: Optional[str] = ""
    allergies: Optional[str] = ""


class MedicalProfileOut(BaseModel):
    id: int
    user_id: int
    age: Optional[int]
    primary_condition: Optional[str]
    current_treatments: Optional[str]
    allergies: Optional[str]

    class Config:
        from_attributes = True


# --- AI Module Inputs ---
class SymptomTriageInput(BaseModel):
    symptoms: str


class ReportSimplifyInput(BaseModel):
    report_text: str


class DietGeneratorInput(BaseModel):
    condition: str


class DrugInteractionInput(BaseModel):
    medications: List[str]


class OTCFirstAidInput(BaseModel):
    symptoms: str


# --- Cancer Risk Assessment ---
class CancerRiskInput(BaseModel):
    age: int = Field(ge=20, le=100)
    gender: int = Field(ge=0, le=1)  # 0=Female, 1=Male
    bmi: Optional[float] = Field(default=None, ge=12, le=70)
    smoking: int = Field(ge=0, le=2)  # 0=Never, 1=Former, 2=Current
    alcohol: int = Field(ge=0, le=2)  # 0=None, 1=Moderate, 2=Heavy
    physical_activity: int = Field(ge=0, le=2)  # 0=Low, 1=Moderate, 2=High
    chronic_disease: int = Field(ge=0, le=1)  # 0=No, 1=Yes (heart disease, stroke, diabetes)
    fatigue: Optional[int] = Field(default=None, ge=0, le=1)  # 1 = tired / low energy more than half the days


# --- Health Log ---
class HealthLogOut(BaseModel):
    id: int
    module_used: str
    user_input: str
    ai_response: Optional[dict]
    created_at: datetime

    class Config:
        from_attributes = True
