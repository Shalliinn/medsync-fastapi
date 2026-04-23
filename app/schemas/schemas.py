from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, field_validator


# ─── Auth ─────────────────────────────────────────────────────────────────────

class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "staff"
    clinic_id: Optional[str] = None

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        allowed = {"admin", "doctor", "nurse", "staff"}
        if v not in allowed:
            raise ValueError(f"role must be one of {allowed}")
        return v


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    role: str


# ─── Patients ─────────────────────────────────────────────────────────────────

class PatientCreate(BaseModel):
    mrn: str
    full_name: str
    date_of_birth: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    allergies: List[str] = []
    medical_history: dict = {}
    clinic_id: str


class PatientUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    allergies: Optional[List[str]] = None
    medical_history: Optional[dict] = None


class PatientResponse(BaseModel):
    id: str
    mrn: str
    full_name: str
    date_of_birth: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    allergies: List[str] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Appointments ─────────────────────────────────────────────────────────────

class AppointmentCreate(BaseModel):
    patient_id: str
    clinic_id: str
    provider_name: str
    appointment_type: str = "general"
    scheduled_at: datetime
    duration_minutes: int = 30
    notes: Optional[str] = None

    @field_validator("appointment_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"general", "follow_up", "urgent", "specialist"}
        if v not in allowed:
            raise ValueError(f"type must be one of {allowed}")
        return v


class AppointmentUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    scheduled_at: Optional[datetime] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        allowed = {"scheduled", "confirmed", "completed", "cancelled", "no_show"}
        if v not in allowed:
            raise ValueError(f"status must be one of {allowed}")
        return v


class AppointmentResponse(BaseModel):
    id: str
    patient_id: str
    provider_name: str
    appointment_type: str
    scheduled_at: datetime
    duration_minutes: int
    status: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Clinics ──────────────────────────────────────────────────────────────────

class ClinicCreate(BaseModel):
    name: str
    address: Optional[str] = None
    timezone: str = "UTC"


class ClinicResponse(BaseModel):
    id: str
    name: str
    address: Optional[str] = None
    timezone: str
    created_at: datetime

    model_config = {"from_attributes": True}
