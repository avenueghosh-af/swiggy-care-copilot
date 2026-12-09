from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.agent import run_agent
from src.memory import Memory
from src.predict import RISK_THRESHOLD, load_model, predict_one
from src.text import classify_ticket
from src.tools import ORDER_ID

app = FastAPI(title="Swiggy Care Copilot")
sessions = {}
session_lock = Lock()


class CleanOrder(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    order_id: str
    customer_id: str = Field(min_length=1)
    order_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    order_hour: int = Field(ge=0, le=23)
    city: str
    city_tier: str
    cuisine_category: str
    membership_level: str = Field(pattern=r"^(Basic|Silver|Gold)$")
    payment_mode: str
    weather: str
    items_count: int = Field(gt=0)
    order_value_inr: float = Field(ge=0)
    delivery_distance_km: float = Field(ge=0)
    promised_eta_min: int = Field(gt=0)
    actual_delivery_min: int = Field(ge=0)
    restaurant_rating: float = Field(ge=0, le=5)
    customer_age: float = Field(ge=0)
    customer_tenure_days: int = Field(ge=0)
    orders_last_90d: int = Field(ge=0)
    avg_order_value_inr: float = Field(ge=0)
    is_high_value_order: bool

    @field_validator("order_id")
    @classmethod
    def valid_order_id(cls, value):
        if not ORDER_ID.fullmatch(value):
            raise ValueError("Expected ORD followed by six digits.")
        return value


class Ticket(BaseModel):
    text: str = Field(min_length=1, max_length=4000)

    @field_validator("text")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Enter a ticket message.")
        return value


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(min_length=1, max_length=100)


@app.get("/health")
def health():
    load_model("v2")
    return {"status": "ok", "model_version": "v2"}


@app.post("/predict-risk")
def predict_risk(payload: CleanOrder):
    try:
        probability = predict_one(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cleaned-order values.") from exc
    return {"probability": probability, "threshold": RISK_THRESHOLD, "flag": probability >= RISK_THRESHOLD}


@app.post("/triage")
def triage(payload: Ticket):
    category, confidence = classify_ticket(payload.text)
    return {"category": category, "confidence": confidence}


@app.post("/ask")
def ask(payload: AgentRequest):
    if not payload.message.strip() or not payload.session_id.strip():
        raise HTTPException(status_code=422, detail="Enter a message and session ID.")
    with session_lock:
        if payload.session_id not in sessions:
            sessions[payload.session_id] = Memory()
        result = run_agent(payload.message, sessions[payload.session_id])
    return {"answer": result["answer"], "trace": result["trace"]}
