from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, schemas
from ..auth import require_role, get_current_user

router = APIRouter(prefix="/payments", tags=["payments"])


def bill_out(p: models.Payment) -> dict:
    return {"request_id": p.request_id, "amount": p.amount, "details": p.details,
            "status": p.status, "method": p.method,
            "created_at": p.created_at, "paid_at": p.paid_at}


@router.post("/{request_id}/bill")
def create_bill(request_id: int, data: schemas.BillIn, user=Depends(require_role("garage")),
                db: Session = Depends(get_db)):
    r = db.get(models.ServiceRequest, request_id)
    if not r or r.garage.owner_id != user.id:
        raise HTTPException(404, "Request not found")
    if r.status != "completed":
        raise HTTPException(400, "Mark the repair as completed before billing")
    if r.payment:
        raise HTTPException(400, "Bill already generated")
    p = models.Payment(request_id=r.id, amount=data.amount, details=data.details)
    db.add(p)
    db.commit()
    db.refresh(p)
    return bill_out(p)


@router.get("/{request_id}")
def get_bill(request_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    r = db.get(models.ServiceRequest, request_id)
    if not r:
        raise HTTPException(404, "Request not found")
    if not (r.customer_id == user.id or r.garage.owner_id == user.id):
        raise HTTPException(403, "Not allowed")
    if not r.payment:
        raise HTTPException(404, "No bill yet")
    return bill_out(r.payment)


@router.post("/{request_id}/pay")
def record_payment(request_id: int, data: schemas.PayIn, user=Depends(require_role("garage")),
                   db: Session = Depends(get_db)):
    r = db.get(models.ServiceRequest, request_id)
    if not r or r.garage.owner_id != user.id:
        raise HTTPException(404, "Request not found")
    if not r.payment:
        raise HTTPException(400, "Generate the bill first")
    if r.payment.status == "paid":
        raise HTTPException(400, "Already paid")
    r.payment.status = "paid"
    r.payment.method = data.method
    r.payment.paid_at = datetime.utcnow()
    db.commit()
    return bill_out(r.payment)
