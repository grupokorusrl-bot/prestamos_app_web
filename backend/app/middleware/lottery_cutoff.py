from datetime import datetime, timedelta, date
from typing import Optional, Set
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.lottery import LotteryDrawSchedule
from app.schemas.lottery import LotteryTicketCreate


_DAY_MAP = {
    0: "mon",
    1: "tue",
    2: "wed",
    3: "thu",
    4: "fri",
    5: "sat",
    6: "sun",
}


def _parse_days(days: str) -> Set[str]:
    return {d.strip().lower() for d in days.split(",") if d.strip()}


def _resolve_schedule(
    db: Session,
    organization_id: Optional[int],
    data: LotteryTicketCreate
) -> LotteryDrawSchedule:
    query = db.query(LotteryDrawSchedule).filter(LotteryDrawSchedule.active == True)

    if data.draw_schedule_id:
        schedule = query.filter(LotteryDrawSchedule.id == data.draw_schedule_id).first()
        if schedule and organization_id and schedule.organization_id not in [None, organization_id]:
            schedule = None
    else:
        if not data.draw_time:
            raise HTTPException(status_code=400, detail="Debe indicar draw_schedule_id o draw_time")
        schedule = query.filter(
            LotteryDrawSchedule.lottery_name == data.lottery_name,
            LotteryDrawSchedule.draw_time == data.draw_time,
        ).first()

    if not schedule:
        raise HTTPException(status_code=400, detail="Horario de sorteo no configurado")

    return schedule


def get_ticket_data(data: LotteryTicketCreate) -> LotteryTicketCreate:
    return data


def validate_lottery_cutoff(
    data: LotteryTicketCreate = Depends(get_ticket_data),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Middleware de validación: bloquea ventas 30 minutos antes del sorteo.
    Se basa en la tabla lottery_draw_schedules.
    """
    schedule = _resolve_schedule(db, getattr(current_user, "organization_id", None), data)

    tz = None
    if schedule.timezone:
        try:
            tz = ZoneInfo(schedule.timezone)
        except Exception:
            tz = None

    now = datetime.now(tz) if tz else datetime.utcnow()
    draw_date = data.draw_date or now.date()

    if isinstance(draw_date, date) is False:
        raise HTTPException(status_code=400, detail="Fecha de sorteo inválida")

    days = _parse_days(schedule.days_of_week)
    weekday_token = _DAY_MAP[draw_date.weekday()]

    if weekday_token not in days:
        raise HTTPException(status_code=400, detail="El sorteo no está disponible para esa fecha")

    draw_dt = datetime.combine(draw_date, schedule.draw_time)
    if tz:
        draw_dt = draw_dt.replace(tzinfo=tz)

    cutoff = draw_dt - timedelta(minutes=schedule.cutoff_minutes or 30)

    if now >= cutoff:
        raise HTTPException(
            status_code=400,
            detail="Ventas cerradas por horario de sorteo"
        )

    return schedule
