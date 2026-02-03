from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, Float, Boolean, Time, UniqueConstraint
from sqlalchemy.sql import func
from app.core.database import Base


class LotterySale(Base):
    __tablename__ = "lottery_sales"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    seller_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    lottery_name = Column(String(100), nullable=False, index=True)
    bet_type = Column(String(50), nullable=False)
    numbers = Column(String(50), nullable=False)

    amount = Column(Float, default=0)
    commission = Column(Float, default=0)
    draw_date = Column(Date)

    status = Column(String(20), default="active")  # active, void
    void_reason = Column(String(255))
    note = Column(String(255))

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LotteryDrawSchedule(Base):
    __tablename__ = "lottery_draw_schedules"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)

    lottery_name = Column(String(100), nullable=False, index=True)
    draw_time = Column(Time, nullable=False)
    days_of_week = Column(String(20), nullable=False)  # mon,tue,wed,thu,fri,sat,sun
    cutoff_minutes = Column(Integer, default=30)
    timezone = Column(String(50), default="America/Santo_Domingo")
    active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "lottery_name",
            "draw_time",
            "days_of_week",
            name="uq_lottery_draw_schedule"
        ),
    )


class LotteryResult(Base):
    __tablename__ = "lottery_results"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    draw_schedule_id = Column(Integer, ForeignKey("lottery_draw_schedules.id"), index=True)

    lottery_name = Column(String(100), nullable=False, index=True)
    draw_date = Column(Date, nullable=False, index=True)
    draw_time = Column(Time)

    first_prize = Column(String(4))
    second_prize = Column(String(4))
    third_prize = Column(String(4))

    source = Column(String(100))  # conectate, json_api, manual
    status = Column(String(20), default="pending")  # pending, confirmed
    fetched_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "lottery_name",
            "draw_date",
            "draw_time",
            name="uq_lottery_result_draw"
        ),
    )


class LotteryTicket(Base):
    __tablename__ = "lottery_tickets"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    collector_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    draw_schedule_id = Column(Integer, ForeignKey("lottery_draw_schedules.id"), index=True)
    batch_id = Column(Integer, ForeignKey("daily_batches.id"), index=True)
    credit_loan_id = Column(Integer, ForeignKey("loans.id"), index=True)

    lottery_name = Column(String(100), nullable=False, index=True)
    draw_date = Column(Date, nullable=False, index=True)
    draw_time = Column(Time)

    bet_type = Column(String(50), nullable=False)
    numbers = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)

    payout_expected = Column(Float, default=0)
    payout_actual = Column(Float, default=0)

    payment_method = Column(String(20), default="cash")  # cash, credito
    cash_applied = Column(Float, default=0)
    credit_applied = Column(Float, default=0)

    status = Column(String(20), default="pending")  # pending, winner, loser, paid_out, void
    ticket_number = Column(String(50), unique=True, index=True)

    gps_lat = Column(Float)
    gps_lng = Column(Float)
    gps_accuracy = Column(Float)
    gps_captured_at = Column(DateTime(timezone=True))

    receipt_channel = Column(String(20))  # whatsapp, sms
    receipt_status = Column(String(20))   # sent, failed, unconfirmed
    receipt_sent_at = Column(DateTime(timezone=True))
    receipt_error = Column(String(255))

    note = Column(String(255))
    void_reason = Column(String(255))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    paid_out_at = Column(DateTime(timezone=True))
