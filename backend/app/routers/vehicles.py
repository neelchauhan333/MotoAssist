from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, schemas
from ..auth import require_role

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


@router.post("", response_model=schemas.VehicleOut)
def add_vehicle(data: schemas.VehicleIn, user=Depends(require_role("customer")),
                db: Session = Depends(get_db)):
    v = models.Vehicle(owner_id=user.id, **data.model_dump())
    db.add(v)
    db.commit()
    db.refresh(v)
    return v


@router.get("/mine", response_model=list[schemas.VehicleOut])
def my_vehicles(user=Depends(require_role("customer")), db: Session = Depends(get_db)):
    return db.query(models.Vehicle).filter(models.Vehicle.owner_id == user.id).all()
