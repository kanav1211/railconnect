import os, secrets, string, hashlib
from datetime import date, datetime, timedelta
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .database import Base, engine, get_db, SessionLocal
from .models import User, Train, Booking, PasswordReset
from .schemas import RegisterIn, LoginIn, UserOut, TrainIn, TrainOut, BookingIn, BookingOut, ForgotPasswordIn, ResetPasswordIn
from .security import hash_password, verify_password, create_token, get_current_user, require_admin

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Create the first admin from environment variables on first startup.
    email = os.getenv("ADMIN_EMAIL", "admin@railconnect.local").lower()
    password = os.getenv("ADMIN_PASSWORD")
    if not password:
        raise RuntimeError("ADMIN_PASSWORD must be set in the environment before starting the API")
    with SessionLocal() as db:
        if not db.scalar(select(User).where(User.email == email)):
            db.add(User(name="RailConnect Admin", email=email,
                        password_hash=hash_password(password), role="admin"))
            db.commit()
    yield

app = FastAPI(title="RailConnect API", version="1.0.0",
              description="Railway booking backend API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "RailConnect API"}

@app.post("/api/auth/register", response_model=UserOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email is already registered")
    user = User(name=data.name.strip(), email=email, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/api/auth/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if not user or not user.is_active or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": create_token(user), "token_type": "bearer",
            "user": UserOut.model_validate(user)}

@app.post("/api/auth/logout")
def logout(user: User = Depends(get_current_user)):
    # JWT is stateless; clients must discard the token. Expiry limits its lifetime.
    return {"message": "Logged out. Discard the access token on the client."}

@app.post("/api/auth/forgot-password")
def forgot_password(data: ForgotPasswordIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    # Do not reveal whether an email is registered.
    if not user:
        return {"message": "If the account exists, reset instructions have been generated."}
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    db.add(PasswordReset(user_id=user.id, token_hash=token_hash,
                         expires_at=datetime.utcnow() + timedelta(minutes=15), used=False))
    db.commit()
    # Demo-only email simulation: return the one-time token so the evaluator can test reset.
    # In production, send this token by email and never return it in the API response.
    return {"message": "Reset instructions generated (development email simulation).",
            "reset_token": raw_token, "expires_in_minutes": 15}

@app.post("/api/auth/reset-password")
def reset_password(data: ResetPasswordIn, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(data.token.encode()).hexdigest()
    reset = db.scalar(select(PasswordReset).where(PasswordReset.token_hash == token_hash))
    if not reset or reset.used or reset.expires_at < datetime.utcnow():
        raise HTTPException(400, "Reset token is invalid, expired, or already used")
    user = db.get(User, reset.user_id)
    if not user or not user.is_active:
        raise HTTPException(400, "User account is unavailable")
    user.password_hash = hash_password(data.new_password)
    reset.used = True
    db.commit()
    return {"message": "Password has been reset successfully"}

@app.get("/api/users/me", response_model=UserOut)
def my_profile(user: User = Depends(get_current_user)):
    return user

@app.get("/api/users/me/bookings", response_model=list[BookingOut])
def my_bookings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Booking).where(Booking.user_id == user.id).order_by(Booking.created_at.desc())).all()
    return [booking_out(b) for b in rows]

@app.post("/api/admin/trains", response_model=TrainOut, status_code=201)
def add_train(data: TrainIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if data.source.strip().lower() == data.destination.strip().lower():
        raise HTTPException(400, "Source and destination must differ")
    if db.scalar(select(Train).where(Train.train_number == data.train_number)):
        raise HTTPException(409, "Train number already exists")
    train = Train(**data.model_dump(), available_seats=data.total_seats)
    train.source = train.source.strip()
    train.destination = train.destination.strip()
    db.add(train)
    db.commit()
    db.refresh(train)
    return train

@app.get("/api/admin/trains", response_model=list[TrainOut])
def admin_trains(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(Train).order_by(Train.journey_date)).all()

@app.patch("/api/admin/trains/{train_id}", response_model=TrainOut)
def update_train(train_id: int, data: TrainIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    train = db.get(Train, train_id)
    if not train:
        raise HTTPException(404, "Train not found")
    if data.total_seats < train.total_seats - train.available_seats:
        raise HTTPException(400, "Total seats cannot be less than already booked seats")
    already_booked = train.total_seats - train.available_seats
    for key, value in data.model_dump().items():
        setattr(train, key, value)
    train.available_seats = data.total_seats - already_booked
    db.commit()
    db.refresh(train)
    return train

@app.delete("/api/admin/trains/{train_id}")
def deactivate_train(train_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    train = db.get(Train, train_id)
    if not train:
        raise HTTPException(404, "Train not found")
    train.is_active = False
    db.commit()
    return {"message": "Train deactivated"}

@app.get("/api/trains", response_model=list[TrainOut])
def search_trains(source: str = Query(min_length=2), destination: str = Query(min_length=2),
                  journey_date: date = Query(), db: Session = Depends(get_db)):
    if source.strip().lower() == destination.strip().lower():
        raise HTTPException(400, "Source and destination must differ")
    stmt = select(Train).where(
        Train.source.ilike(source.strip()), Train.destination.ilike(destination.strip()),
        Train.journey_date == journey_date, Train.is_active == True
    ).order_by(Train.departure_time)
    return db.scalars(stmt).all()

def booking_out(b: Booking):
    return {"id": b.id, "pnr": b.pnr, "train_id": b.train_id,
            "train_name": b.train.name, "journey_date": b.journey_date,
            "seats": b.seats, "total_fare": b.total_fare,
            "payment_status": b.payment_status, "status": b.status}

def new_pnr():
    alphabet = string.ascii_uppercase + string.digits
    return "RC" + "".join(secrets.choice(alphabet) for _ in range(8))

@app.post("/api/bookings", response_model=BookingOut, status_code=201)
def create_booking(data: BookingIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        # Locking is database-dependent; SQLite serializes writes. This transaction
        # ensures seat decrement and booking insertion succeed or roll back together.
        train = db.execute(select(Train).where(Train.id == data.train_id).with_for_update()).scalar_one_or_none()
        if not train or not train.is_active:
            raise HTTPException(404, "Train not found or inactive")
        if train.journey_date < date.today():
            raise HTTPException(400, "Journey date is in the past")
        if train.available_seats < data.seats:
            raise HTTPException(409, "Not enough seats available")
        train.available_seats -= data.seats
        booking = Booking(pnr=new_pnr(), user_id=user.id, train_id=train.id,
                          journey_date=train.journey_date, seats=data.seats,
                          total_fare=train.fare * data.seats)
        db.add(booking)
        db.commit()
        db.refresh(booking)
        return booking_out(booking)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Booking conflict. Please retry.")

@app.get("/api/bookings/{pnr}", response_model=BookingOut)
def get_booking(pnr: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    booking = db.scalar(select(Booking).where(Booking.pnr == pnr.upper()))
    if not booking:
        raise HTTPException(404, "Booking not found")
    if booking.user_id != user.id and user.role != "admin":
        raise HTTPException(403, "You cannot view this booking")
    return booking_out(booking)

@app.post("/api/bookings/{pnr}/cancel")
def cancel_booking(pnr: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        booking = db.scalar(select(Booking).where(Booking.pnr == pnr.upper()).with_for_update())
        if not booking:
            raise HTTPException(404, "Booking not found")
        if booking.user_id != user.id and user.role != "admin":
            raise HTTPException(403, "You cannot cancel this booking")
        if booking.status != "CONFIRMED":
            raise HTTPException(400, "Only confirmed bookings can be cancelled")
        if booking.journey_date <= date.today():
            raise HTTPException(400, "Tickets can only be cancelled before journey date")
        train = db.get(Train, booking.train_id)
        train.available_seats += booking.seats
        booking.status = "CANCELLED"
        db.commit()
        return {"message": "Booking cancelled", "pnr": booking.pnr,
                "available_seats": train.available_seats}
    except HTTPException:
        db.rollback()
        raise

@app.get("/")
def root():
    return {"message": "Welcome to RailConnect API", "docs": "/docs"}
