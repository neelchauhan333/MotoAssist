from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, schemas
from ..auth import require_role, get_current_user

router = APIRouter(prefix="/requests", tags=["requests"])


def to_out(r: models.ServiceRequest) -> dict:
    p = r.payment
    return {
        "id": r.id, "status": r.status, "description": r.description,
        "latitude": r.latitude, "longitude": r.longitude,
        "created_at": r.created_at, "updated_at": r.updated_at,
        "customer_id": r.customer_id, "customer_name": r.customer.name,
        "customer_phone": r.customer.phone,
        "vehicle": f"{r.vehicle.make_model} ({r.vehicle.reg_number})",
        "garage_id": r.garage_id, "garage_name": r.garage.name,
        "mechanic_id": r.mechanic_id,
        "mechanic_name": r.mechanic.name if r.mechanic else None,
        "bill_amount": p.amount if p else None,
        "payment_status": p.status if p else None,
    }


def log(db, req, status, note=""):
    req.status = status
    req.updated_at = datetime.utcnow()
    db.add(models.StatusHistory(request_id=req.id, status=status, note=note))


def my_garage(db, user):
    g = db.query(models.Garage).filter(models.Garage.owner_id == user.id).first()
    if not g:
        raise HTTPException(400, "Register your garage first")
    return g


def my_mechanic(db, user):
    m = db.query(models.Mechanic).filter(models.Mechanic.user_id == user.id).first()
    if not m:
        raise HTTPException(400, "Mechanic profile not found")
    return m


def load(db, request_id) -> models.ServiceRequest:
    r = db.get(models.ServiceRequest, request_id)
    if not r:
        raise HTTPException(404, "Request not found")
    return r


@router.post("")
def create_request(data: schemas.RequestIn, user=Depends(require_role("customer")),
                   db: Session = Depends(get_db)):
    vehicle = db.get(models.Vehicle, data.vehicle_id)
    if not vehicle or vehicle.owner_id != user.id:
        raise HTTPException(400, "Choose one of your own vehicles")
    if not db.get(models.Garage, data.garage_id):
        raise HTTPException(400, "Garage not found")
    r = models.ServiceRequest(customer_id=user.id, status="pending", **data.model_dump())
    db.add(r)
    db.flush()
    log(db, r, "pending", "Request created")
    db.commit()
    db.refresh(r)
    return to_out(r)


@router.get("/mine")
def customer_requests(user=Depends(require_role("customer")), db: Session = Depends(get_db)):
    rows = (db.query(models.ServiceRequest)
            .filter(models.ServiceRequest.customer_id == user.id)
            .order_by(models.ServiceRequest.id.desc()).all())
    return [to_out(r) for r in rows]


@router.get("/garage")
def garage_requests(user=Depends(require_role("garage")), db: Session = Depends(get_db)):
    g = my_garage(db, user)
    rows = (db.query(models.ServiceRequest)
            .filter(models.ServiceRequest.garage_id == g.id)
            .order_by(models.ServiceRequest.id.desc()).all())
    return [to_out(r) for r in rows]


@router.get("/mechanic")
def mechanic_requests(user=Depends(require_role("mechanic")), db: Session = Depends(get_db)):
    m = my_mechanic(db, user)
    rows = (db.query(models.ServiceRequest)
            .filter(models.ServiceRequest.mechanic_id == m.id)
            .order_by(models.ServiceRequest.id.desc()).all())
    return [to_out(r) for r in rows]


@router.get("/{request_id}")
def get_request(request_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    r = load(db, request_id)
    allowed = (r.customer_id == user.id or r.garage.owner_id == user.id
               or (r.mechanic and r.mechanic.user_id == user.id))
    if not allowed:
        raise HTTPException(403, "Not your request")
    return to_out(r)


@router.get("/{request_id}/history")
def history(request_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    load(db, request_id)
    rows = (db.query(models.StatusHistory)
            .filter(models.StatusHistory.request_id == request_id)
            .order_by(models.StatusHistory.id).all())
    return [{"status": h.status, "note": h.note, "created_at": h.created_at} for h in rows]


@router.post("/{request_id}/respond")
def respond(request_id: int, data: schemas.RespondIn, user=Depends(require_role("garage")),
            db: Session = Depends(get_db)):
    r = load(db, request_id)
    if r.garage.owner_id != user.id:
        raise HTTPException(403, "Not your garage's request")
    if r.status != "pending":
        raise HTTPException(400, f"Request is already {r.status}")
    log(db, r, "accepted" if data.accept else "rejected")
    db.commit()
    return to_out(r)


@router.post("/{request_id}/assign")
def assign(request_id: int, data: schemas.AssignIn, user=Depends(require_role("garage")),
           db: Session = Depends(get_db)):
    r = load(db, request_id)
    if r.garage.owner_id != user.id:
        raise HTTPException(403, "Not your garage's request")
    if r.status not in ("accepted", "assigned"):
        raise HTTPException(400, "Accept the request first")
    mech = db.get(models.Mechanic, data.mechanic_id)
    if not mech or mech.garage_id != r.garage_id:
        raise HTTPException(400, "Mechanic does not belong to your garage")
    r.mechanic_id = mech.id
    log(db, r, "assigned", f"Assigned to {mech.name}")
    db.commit()
    return to_out(r)


@router.post("/{request_id}/status")
def update_status(request_id: int, data: schemas.StatusIn,
                  user=Depends(require_role("mechanic", "garage")),
                  db: Session = Depends(get_db)):
    r = load(db, request_id)
    if user.role == "garage" and r.garage.owner_id != user.id:
        raise HTTPException(403, "Not your garage's request")
    if user.role == "mechanic" and not (r.mechanic and r.mechanic.user_id == user.id):
        raise HTTPException(403, "This request is not assigned to you")
    if r.status in ("pending", "rejected", "accepted", "completed"):
        raise HTTPException(400, f"Cannot update status while request is {r.status}")
    log(db, r, data.status, data.note)
    db.commit()
    return to_out(r)
