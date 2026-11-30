from datetime import date
from pydantic import BaseModel, EmailStr, Field, ConfigDict

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: EmailStr
    role: str

class TrainIn(BaseModel):
    train_number: str = Field(min_length=1, max_length=20)
    name: str
    source: str
    destination: str
    departure_time: str
    arrival_time: str
    journey_date: date
    fare: int = Field(gt=0)
    total_seats: int = Field(gt=0)
    coach_info: str = "Sleeper"

class TrainOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    train_number: str
    name: str
    source: str
    destination: str
    departure_time: str
    arrival_time: str
    journey_date: date
    fare: int
    total_seats: int
    available_seats: int
    coach_info: str
    is_active: bool

class BookingIn(BaseModel):
    train_id: int
    seats: int = Field(gt=0, le=6)

class BookingOut(BaseModel):
    id: int
    pnr: str
    train_id: int
    train_name: str
    journey_date: date
    seats: int
    total_fare: int
    payment_status: str
    status: str


class ForgotPasswordIn(BaseModel):
    email: EmailStr

class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=20)
    new_password: str = Field(min_length=8, max_length=128)
