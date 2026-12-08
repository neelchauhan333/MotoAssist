from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from .database import Base


def now():
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, default="")
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # customer / garage / mechanic
    created_at = Column(DateTime, default=now)


class Garage(Base):
    __tablename__ = "garages"
    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    address = Column(String, default="")
    phone = Column(String, default="")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    mechanics = relationship("Mechanic", back_populates="garage")


class Mechanic(Base):
    __tablename__ = "mechanics"
    id = Column(Integer, primary_key=True)
    garage_id = Column(Integer, ForeignKey("garages.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    phone = Column(String, default="")
    garage = relationship("Garage", back_populates="mechanics")
    user = relationship("User")


class Vehicle(Base):
    __tablename__ = "vehicles"
    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    vehicle_type = Column(String, default="car")  # car / bike
    make_model = Column(String, nullable=False)
    reg_number = Column(String, nullable=False)


class ServiceRequest(Base):
    __tablename__ = "service_requests"
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    garage_id = Column(Integer, ForeignKey("garages.id"), nullable=False)
    mechanic_id = Column(Integer, ForeignKey("mechanics.id"), nullable=True)
    description = Column(Text, default="")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=now)
    updated_at = Column(DateTime, default=now, onupdate=now)

    customer = relationship("User")
    vehicle = relationship("Vehicle")
    garage = relationship("Garage")
    mechanic = relationship("Mechanic")
    payment = relationship("Payment", uselist=False, back_populates="request")


class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True)
    request_id = Column(Integer, ForeignKey("service_requests.id"), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    details = Column(Text, default="")
    status = Column(String, default="unpaid")  # unpaid / paid
    method = Column(String, nullable=True)  # cash / upi
    created_at = Column(DateTime, default=now)
    paid_at = Column(DateTime, nullable=True)
    request = relationship("ServiceRequest", back_populates="payment")


class StatusHistory(Base):
    __tablename__ = "request_status_history"
    id = Column(Integer, primary_key=True)
    request_id = Column(Integer, ForeignKey("service_requests.id"), nullable=False)
    status = Column(String, nullable=False)
    note = Column(String, default="")
    created_at = Column(DateTime, default=now)
