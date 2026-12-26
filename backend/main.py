
from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from backend.auth import create_user, get_user_by_token
from backend.routers.restaurants import router as restaurant_router
from backend.routers.menu import router as menu_router
from backend.routers.cart import router as cart_router
from backend.orders import router as order_router
from backend.routers.orders import router as tracking_router
from backend.database import create_tables
from backend.chatbot import router as chatbot_router
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.database import get_connection
from backend.routers.cart import get_authenticated_user


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(title="Twiggy Genie API", lifespan=lifespan)
cors_origins = [v.strip() for v in os.getenv("CORS_ORIGINS", "*").split(",") if v.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(restaurant_router, prefix="/api")
app.include_router(menu_router, prefix="/api")
app.include_router(cart_router, prefix="/api")
app.include_router(order_router, prefix="/api")
app.include_router(tracking_router, prefix="/api")
app.include_router(chatbot_router, prefix="/api")


class UserProfile(BaseModel):
    diet: str
    allergens: list[str] = []
    city: str
    budget: float = 500
    delivery_address: str | None = None
    delivery_lat: float | None = None
    delivery_lng: float | None = None


@app.get("/")
def home():
    return {"message": "Welcome to Twiggy Genie API!"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/eval/token")
def generate_token(profile: UserProfile):

    if profile.diet not in ["veg", "jain", "eggetarian", "nonveg"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid diet preference"
        )

    if profile.budget <= 0:
        raise HTTPException(
            status_code=400,
            detail="Budget must be greater than zero"
        )

    token = create_user(
        profile.diet,
        profile.allergens,
        profile.city,
        profile.budget,
        profile.delivery_address,
        profile.delivery_lat,
        profile.delivery_lng,
    )

    return {"token": token}


class Login(BaseModel):
    token: str


@app.post("/api/login")
def login(payload: Login):
    user = get_user_by_token(payload.token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid bearer token")
    return {"token": payload.token, "profile": {
        "id": user["id"], "diet": user["diet"],
        "allergens": [a for a in (user["allergens"] or "").split(",") if a],
        "city": user["city"], "budget": user["budget"],
        "delivery_address": user["delivery_address"] if "delivery_address" in user.keys() else None,
        "delivery_lat": user["delivery_lat"] if "delivery_lat" in user.keys() else None,
        "delivery_lng": user["delivery_lng"] if "delivery_lng" in user.keys() else None,
        "delivery_address": user["delivery_address"] if "delivery_address" in user.keys() else None,
        "delivery_lat": user["delivery_lat"] if "delivery_lat" in user.keys() else None,
        "delivery_lng": user["delivery_lng"] if "delivery_lng" in user.keys() else None,
    }}


security = HTTPBearer()


@app.get("/api/profile")
def get_profile(credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = get_authenticated_user(credentials)
    return {
        "id": user["id"], "diet": user["diet"], "allergens": [a for a in (user["allergens"] or "").split(",") if a],
        "city": user["city"], "budget": user["budget"],
    }


class ProfileUpdate(BaseModel):
    diet: str | None = None
    allergens: list[str] = []
    city: str | None = None
    budget: float | None = None
    delivery_address: str | None = None
    delivery_lat: float | None = None
    delivery_lng: float | None = None


@app.put("/api/profile")
def update_profile(profile: ProfileUpdate, credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = get_authenticated_user(credentials)
    diet = profile.diet or user["diet"]
    city = profile.city or user["city"]
    budget = profile.budget if profile.budget is not None else user["budget"]
    if diet not in ["veg", "jain", "eggetarian", "nonveg"]:
        raise HTTPException(status_code=400, detail="Invalid diet preference")
    if budget <= 0:
        raise HTTPException(status_code=400, detail="Budget must be greater than zero")
    connection = get_connection()
    connection.execute(
        "UPDATE users SET diet=?, allergens=?, city=?, budget=?, delivery_address=?, delivery_lat=?, delivery_lng=? WHERE id=?",
        (
            diet,
            ",".join(a.strip().lower() for a in profile.allergens),
            city,
            budget,
            profile.delivery_address if profile.delivery_address is not None else (user["delivery_address"] if "delivery_address" in user.keys() else None),
            profile.delivery_lat if profile.delivery_lat is not None else (user["delivery_lat"] if "delivery_lat" in user.keys() else None),
            profile.delivery_lng if profile.delivery_lng is not None else (user["delivery_lng"] if "delivery_lng" in user.keys() else None),
            user["id"],
        ),
    )
    connection.commit()
    connection.close()
    return get_profile(credentials)
