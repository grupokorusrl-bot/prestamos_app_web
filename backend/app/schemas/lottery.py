from datetime import date, time
from typing import Optional
from pydantic import BaseModel, Field


class LotteryTicketCreate(BaseModel):
    client_id: int
    lottery_name: str
    bet_type: str
    numbers: str
    amount: float
    payment_method: str = "cash"  # cash, credito

    draw_date: Optional[date] = None
    draw_schedule_id: Optional[int] = None
    draw_time: Optional[time] = None

    gps_lat: float = Field(..., description="Latitud GPS del punto de venta")
    gps_lng: float = Field(..., description="Longitud GPS del punto de venta")
    gps_accuracy: Optional[float] = None

    note: Optional[str] = None
    credit_loan_id: Optional[int] = None
    send_receipt: bool = True


class LotteryTicketUpdateStatus(BaseModel):
    status: str
    payout_actual: Optional[float] = None
    paid_out: Optional[bool] = False
