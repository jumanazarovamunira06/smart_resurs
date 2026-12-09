from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

import analytics
import schemas
from database import Base, engine, get_db
from models import Appliance, Reading, Setting
from tariffs import RESOURCES, merge_tariffs

Base.metadata.create_all(bind=engine)

api_router = APIRouter(prefix="/api")


def load_tariffs(db: Session) -> dict:
    saved = db.get(Setting, "tariffs")
    return merge_tariffs(saved.value if saved else None)


# ───────────── Hisoblagich ko'rsatkichlari ─────────────

@api_router.post("/readings", response_model=schemas.ReadingOut)
def create_reading(reading_in: schemas.ReadingCreate, db: Session = Depends(get_db)):
    last = db.scalar(
        select(Reading)
        .where(Reading.resource == reading_in.resource, Reading.date <= reading_in.date)
        .order_by(Reading.date.desc(), Reading.id.desc())
    )
    if last and reading_in.value < last.value and not reading_in.note:
        raise HTTPException(
            status_code=400,
            detail=(f"Ko'rsatkich oldingisidan ({last.value}, {last.date}) kichik. "
                    "Hisoblagich almashtirilgan bo'lsa, izohda shuni yozing."),
        )
    reading = Reading(**reading_in.model_dump())
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


@api_router.get("/readings", response_model=List[schemas.ReadingOut])
def get_readings(resource: schemas.ResourceType | None = None, db: Session = Depends(get_db)):
    stmt = select(Reading).order_by(Reading.date.desc(), Reading.id.desc())
    if resource:
        stmt = stmt.where(Reading.resource == resource)
    return db.scalars(stmt).all()


@api_router.delete("/readings/{reading_id}")
def delete_reading(reading_id: int, db: Session = Depends(get_db)):
    reading = db.get(Reading, reading_id)
    if not reading:
        raise HTTPException(status_code=404, detail=f"{reading_id} idli ko'rsatkich topilmadi")
    db.delete(reading)
    db.commit()
    return {"detail": "Ko'rsatkich o'chirildi"}


# ───────────── Qurilmalar ─────────────

@api_router.post("/appliances", response_model=schemas.ApplianceOut)
def create_appliance(appliance_in: schemas.ApplianceCreate, db: Session = Depends(get_db)):
    appliance = Appliance(**appliance_in.model_dump())
    db.add(appliance)
    db.commit()
    db.refresh(appliance)
    return appliance


@api_router.get("/appliances", response_model=List[schemas.ApplianceOut])
def get_appliances(db: Session = Depends(get_db)):
    return db.scalars(select(Appliance).order_by(Appliance.id)).all()


@api_router.put("/appliances/{appliance_id}", response_model=schemas.ApplianceOut)
def update_appliance(appliance_id: int, appliance_in: schemas.ApplianceCreate, db: Session = Depends(get_db)):
    appliance = db.get(Appliance, appliance_id)
    if not appliance:
        raise HTTPException(status_code=404, detail=f"{appliance_id} idli qurilma topilmadi")
    for key, value in appliance_in.model_dump().items():
        setattr(appliance, key, value)
    db.commit()
    db.refresh(appliance)
    return appliance


@api_router.delete("/appliances/{appliance_id}")
def delete_appliance(appliance_id: int, db: Session = Depends(get_db)):
    appliance = db.get(Appliance, appliance_id)
    if not appliance:
        raise HTTPException(status_code=404, detail=f"{appliance_id} idli qurilma topilmadi")
    db.delete(appliance)
    db.commit()
    return {"detail": "Qurilma o'chirildi"}


# ───────────── Tariflar ─────────────

@api_router.get("/tariffs")
def get_tariffs(db: Session = Depends(get_db)):
    return {"resources": RESOURCES, "tariffs": load_tariffs(db)}


@api_router.put("/tariffs")
def update_tariffs(tariffs_in: schemas.TariffsUpdate, db: Session = Depends(get_db)):
    if tariffs_in.electricity:
        limits = [limit for limit, _ in tariffs_in.electricity.tiers]
        if limits[-1] is not None or any(l is None for l in limits[:-1]) or limits[:-1] != sorted(limits[:-1]):
            raise HTTPException(status_code=400,
                                detail="Elektr pog'onalari o'sib borishi, oxirgisi esa null (cheksiz) bo'lishi kerak")
    saved = db.get(Setting, "tariffs")
    current = dict(saved.value) if saved else {}
    current.update(tariffs_in.model_dump(exclude_none=True))
    if saved:
        saved.value = current
    else:
        db.add(Setting(key="tariffs", value=current))
    db.commit()
    return {"resources": RESOURCES, "tariffs": load_tariffs(db)}


@api_router.delete("/tariffs")
def reset_tariffs(db: Session = Depends(get_db)):
    saved = db.get(Setting, "tariffs")
    if saved:
        db.delete(saved)
        db.commit()
    return {"resources": RESOURCES, "tariffs": load_tariffs(db)}


# ───────────── Tahlil ─────────────

@api_router.get("/analysis")
def get_analysis(db: Session = Depends(get_db)):
    readings = db.scalars(select(Reading)).all()
    appliances = db.scalars(select(Appliance)).all()
    return analytics.analyze(readings, appliances, load_tariffs(db))


@api_router.get("/estimate")
def estimate_cost(resource: schemas.ResourceType, amount: float, month: int = 1, db: Session = Depends(get_db)):
    """Berilgan oylik sarf uchun to'lovni hisoblash (kalkulyator)."""
    from tariffs import cost
    if amount < 0 or not 1 <= month <= 12:
        raise HTTPException(status_code=400, detail="amount >= 0, month 1..12 bo'lishi kerak")
    return {"resource": resource, "amount": amount, "month": month,
            "cost": round(cost(resource, amount, month, load_tariffs(db)))}
