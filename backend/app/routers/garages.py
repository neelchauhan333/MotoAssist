from math import radians, sin, cos, asin, sqrt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, schemas
from ..auth import require_role, hash_password

router = APIRouter(prefix="/garages", tags=["garages"])


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * asin(sqrt(a))


@router.post("", response_model=schemas.GarageOut)
def save_garage(data: schemas.GarageIn, user=Depends(require_role("garage")),
                db: Session = Depends(get_db)):
    """Create the owner's garage, or update it if it already exists."""
    garage = db.query(models.Garage).filter(models.Garage.owner_id == user.id).first()
    if not garage:
        garage = models.Garage(owner_id=user.id, **data.model_dump())
        db.add(garage)
    else:
        for k, v in data.model_dump().items():
            setattr(garage, k, v)
    db.commit()
    db.refresh(garage)
    return garage


@router.get("/me", response_model=schemas.GarageOut)
def my_garage(user=Depends(require_role("garage")), db: Session = Depends(get_db)):
    garage = db.query(models.Garage).filter(models.Garage.owner_id == user.id).first()
    if not garage:
        raise HTTPException(404, "You have not registered a garage yet")
    return garage


@router.get("/nearby", response_model=list[schemas.GarageOut])
def nearby(lat: float, lng: float, radius_km: float = 5, db: Session = Depends(get_db)):
    result = []
    for g in db.query(models.Garage).all():
        d = haversine_km(lat, lng, g.latitude, g.longitude)
        if d <= radius_km:
            out = schemas.GarageOut.model_validate(g)
            out.distance_km = round(d, 2)
            result.append(out)
    result.sort(key=lambda g: g.distance_km)
    return result


@router.post("/me/mechanics")
def add_mechanic(data: schemas.MechanicIn, user=Depends(require_role("garage")),
                 db: Session = Depends(get_db)):
    garage = db.query(models.Garage).filter(models.Garage.owner_id == user.id).first()
    if not garage:
        raise HTTPException(400, "Register your garage first")
    email = data.email.strip().lower()
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(400, "Email already registered")
    m_user = models.User(name=data.name, email=email, phone=data.phone,
                         password_hash=hash_password(data.password), role="mechanic")
    db.add(m_user)
    db.flush()
    mech = models.Mechanic(garage_id=garage.id, user_id=m_user.id, name=data.name, phone=data.phone)
    db.add(mech)
    db.commit()
    return {"id": mech.id, "name": mech.name, "phone": mech.phone, "email": email}


@router.get("/me/mechanics")
def list_mechanics(user=Depends(require_role("garage")), db: Session = Depends(get_db)):
    garage = db.query(models.Garage).filter(models.Garage.owner_id == user.id).first()
    if not garage:
        return []
    return [{"id": m.id, "name": m.name, "phone": m.phone, "email": m.user.email}
            for m in garage.mechanics]
