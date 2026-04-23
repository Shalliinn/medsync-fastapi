from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.models.models import User, Patient, Appointment, Clinic
from app.schemas.schemas import (
    UserLogin, UserCreate, TokenResponse,
    PatientCreate, PatientUpdate, PatientResponse,
    AppointmentCreate, AppointmentUpdate, AppointmentResponse,
    ClinicCreate, ClinicResponse,
)
from app.services.auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, require_role,
)

# ─── Auth router ──────────────────────────────────────────────────────────────
auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/register", response_model=TokenResponse, status_code=201)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(User).where(User.email == data.email))
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role=data.role,
        clinic_id=data.clinic_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    return TokenResponse(access_token=token, user_id=user.id, role=user.role)


@auth_router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.email == data.email, User.is_active == True))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    return TokenResponse(access_token=token, user_id=user.id, role=user.role)


@auth_router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return current_user


# ─── Patients router ──────────────────────────────────────────────────────────
patients_router = APIRouter(prefix="/patients", tags=["patients"])


@patients_router.post("", response_model=PatientResponse, status_code=201)
async def create_patient(
    data: PatientCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin", "nurse", "staff")),
):
    existing = await db.scalar(select(Patient).where(Patient.mrn == data.mrn))
    if existing:
        raise HTTPException(status_code=409, detail=f"MRN {data.mrn!r} already exists")

    patient = Patient(**data.model_dump())
    db.add(patient)
    await db.commit()
    await db.refresh(patient)
    return patient


@patients_router.get("", response_model=List[PatientResponse])
async def list_patients(
    clinic_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None, description="Search by name or MRN"),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    q = select(Patient).where(Patient.is_active == True)
    if clinic_id:
        q = q.where(Patient.clinic_id == clinic_id)
    if search:
        q = q.where(
            Patient.full_name.ilike(f"%{search}%") | Patient.mrn.ilike(f"%{search}%")
        )
    q = q.order_by(Patient.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(q)
    return result.scalars().all()


@patients_router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: str,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    patient = await db.get(Patient, patient_id)
    if not patient or not patient.is_active:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@patients_router.patch("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: str,
    data: PatientUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin", "nurse", "doctor")),
):
    patient = await db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(patient, field, value)
    patient.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(patient)
    return patient


@patients_router.delete("/{patient_id}", status_code=204)
async def delete_patient(
    patient_id: str,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    patient = await db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient.is_active = False
    await db.commit()


# ─── Appointments router ──────────────────────────────────────────────────────
appointments_router = APIRouter(prefix="/appointments", tags=["appointments"])


@appointments_router.post("", response_model=AppointmentResponse, status_code=201)
async def create_appointment(
    data: AppointmentCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin", "nurse", "staff", "doctor")),
):
    patient = await db.get(Patient, data.patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    appt = Appointment(**data.model_dump())
    db.add(appt)
    await db.commit()
    await db.refresh(appt)
    return appt


@appointments_router.get("", response_model=List[AppointmentResponse])
async def list_appointments(
    clinic_id: Optional[str] = Query(None),
    patient_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    q = select(Appointment)
    if clinic_id:   q = q.where(Appointment.clinic_id == clinic_id)
    if patient_id:  q = q.where(Appointment.patient_id == patient_id)
    if status:      q = q.where(Appointment.status == status)
    if date_from:   q = q.where(Appointment.scheduled_at >= date_from)
    if date_to:     q = q.where(Appointment.scheduled_at <= date_to)
    q = q.order_by(Appointment.scheduled_at.asc()).limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


@appointments_router.patch("/{appt_id}", response_model=AppointmentResponse)
async def update_appointment(
    appt_id: str,
    data: AppointmentUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin", "nurse", "doctor")),
):
    appt = await db.get(Appointment, appt_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(appt, field, value)

    await db.commit()
    await db.refresh(appt)
    return appt


# ─── Clinics router ───────────────────────────────────────────────────────────
clinics_router = APIRouter(prefix="/clinics", tags=["clinics"])


@clinics_router.post("", response_model=ClinicResponse, status_code=201)
async def create_clinic(
    data: ClinicCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    clinic = Clinic(**data.model_dump())
    db.add(clinic)
    await db.commit()
    await db.refresh(clinic)
    return clinic


@clinics_router.get("", response_model=List[ClinicResponse])
async def list_clinics(db: AsyncSession = Depends(get_db), _: dict = Depends(get_current_user)):
    result = await db.execute(select(Clinic).order_by(Clinic.created_at.desc()))
    return result.scalars().all()


# ─── Stats endpoint ───────────────────────────────────────────────────────────
stats_router = APIRouter(prefix="/stats", tags=["stats"])


@stats_router.get("")
async def get_stats(
    clinic_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    """Dashboard summary stats."""
    patient_q = select(func.count(Patient.id)).where(Patient.is_active == True)
    appt_q    = select(func.count(Appointment.id)).where(Appointment.status == "scheduled")
    today_q   = select(func.count(Appointment.id)).where(
        Appointment.status.in_(["scheduled", "confirmed"]),
        func.date(Appointment.scheduled_at) == func.current_date(),
    )
    if clinic_id:
        patient_q = patient_q.where(Patient.clinic_id == clinic_id)
        appt_q    = appt_q.where(Appointment.clinic_id == clinic_id)
        today_q   = today_q.where(Appointment.clinic_id == clinic_id)

    total_patients  = await db.scalar(patient_q)
    pending_appts   = await db.scalar(appt_q)
    today_appts     = await db.scalar(today_q)

    return {
        "totalPatients": total_patients,
        "pendingAppointments": pending_appts,
        "todayAppointments": today_appts,
    }
