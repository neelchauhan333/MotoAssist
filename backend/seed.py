"""Fills the database with demo data. Run from the backend folder:  python seed.py"""
from app.database import Base, engine, SessionLocal
from app import models
from app.auth import hash_password

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if db.query(models.User).count() > 0:
    print("Database already has data. Delete motoassist.db to reseed.")
    raise SystemExit

def user(name, email, role, phone=""):
    u = models.User(name=name, email=email, phone=phone, role=role,
                    password_hash=hash_password("demo123"))
    db.add(u)
    db.flush()
    return u

customer = user("Demo Customer", "customer@demo.com", "customer", "9000000001")
db.add(models.Vehicle(owner_id=customer.id, vehicle_type="bike",
                      make_model="Honda Activa", reg_number="MH02AB1234"))

# Test location (Andheri, Mumbai): 19.1197, 72.8464 -- last garage is far away on purpose
garages = [
    ("Andheri Auto Care", "Andheri West, Mumbai", 19.1363, 72.8277),
    ("Juhu Motors", "Juhu, Mumbai", 19.1075, 72.8263),
    ("Speedy Bike Garage", "Andheri East, Mumbai", 19.1136, 72.8697),
    ("Bandra Service Hub", "Bandra West, Mumbai", 19.0596, 72.8295),
    ("Borivali Garage (far)", "Borivali, Mumbai", 19.2307, 72.8567),
]
for i, (name, addr, lat, lng) in enumerate(garages, start=1):
    owner = user(f"{name} Owner", f"garage{i}@demo.com", "garage", f"90000001{i:02d}")
    g = models.Garage(owner_id=owner.id, name=name, address=addr,
                      phone=owner.phone, latitude=lat, longitude=lng)
    db.add(g)
    db.flush()
    m_user = user(f"Mechanic {i}", f"mechanic{i}@demo.com", "mechanic", f"90000002{i:02d}")
    db.add(models.Mechanic(garage_id=g.id, user_id=m_user.id, name=m_user.name, phone=m_user.phone))

db.commit()
print("Done. All demo passwords are: demo123")
print("customer@demo.com | garage1@demo.com..garage5@demo.com | mechanic1@demo.com..mechanic5@demo.com")
print("Test location (Andheri): lat 19.1197, lng 72.8464")
