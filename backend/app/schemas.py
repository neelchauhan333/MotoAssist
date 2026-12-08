from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict


class RegisterIn(BaseModel):
    name: str
    email: str
    phone: str = ""
    password: str
    role: Literal["customer", "garage"]


class LoginIn(BaseModel):
    email: str
    password: str


class GarageIn(BaseModel):
    name: str
    address: str = ""
    phone: str = ""
    latitude: float
    longitude: float


class GarageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    address: str
    phone: str
    latitude: float
    longitude: float
    distance_km: Optional[float] = None


class MechanicIn(BaseModel):
    name: str
    phone: str = ""
    email: str
    password: str


class VehicleIn(BaseModel):
    vehicle_type: Literal["car", "bike"] = "car"
    make_model: str
    reg_number: str


class VehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    vehicle_type: str
    make_model: str
    reg_number: str


class RequestIn(BaseModel):
    vehicle_id: int
    garage_id: int
    description: str = ""
    latitude: float
    longitude: float


class RespondIn(BaseModel):
    accept: bool


class AssignIn(BaseModel):
    mechanic_id: int


class StatusIn(BaseModel):
    status: Literal["on_the_way", "arrived", "repairing", "completed"]
    note: str = ""


class BillIn(BaseModel):
    amount: float
    details: str = ""


class PayIn(BaseModel):
    method: Literal["cash", "upi"]
