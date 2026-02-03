from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

from app.core.database import get_db
from app.core.security import require_roles
from app.models.lottery import LotterySale, LotteryTicket, LotteryDrawSchedule
from app.models.client import Client
from app.models.loan import Loan
from app.middleware.lottery_cutoff import validate_lottery_cutoff, get_ticket_data
from app.schemas.lottery import LotteryTicketCreate
from app.services.lottery_service import LotteryService

router = APIRouter()


class LotterySaleCreate(BaseModel):
    lottery_name: str
    bet_type: str
    numbers: str
    amount: float
    commission: Optional[float] = 0
    draw_date: Optional[date] = None
    note: Optional[str] = None


class LotteryVoidRequest(BaseModel):
    reason: Optional[str] = None


@router.post("")
def create_sale(
    data: LotterySaleCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Monto inválido")
    sale = LotterySale(
        organization_id=current_user.organization_id,
        seller_id=current_user.id,
        lottery_name=data.lottery_name,
        bet_type=data.bet_type,
        numbers=data.numbers,
        amount=data.amount,
        commission=data.commission or 0,
        draw_date=data.draw_date or date.today(),
        status="active",
        note=data.note
    )
    db.add(sale)
    db.commit()
    db.refresh(sale)
    return {"id": sale.id}


@router.get("")
def list_sales(
    on_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    q = db.query(LotterySale)
    if current_user.organization_id:
        q = q.filter(LotterySale.organization_id == current_user.organization_id)
    if on_date:
        q = q.filter(LotterySale.draw_date == on_date)
    sales = q.order_by(LotterySale.created_at.desc()).all()
    return [
        {
            "id": s.id,
            "lottery_name": s.lottery_name,
            "bet_type": s.bet_type,
            "numbers": s.numbers,
            "amount": s.amount,
            "commission": s.commission,
            "draw_date": s.draw_date,
            "status": s.status,
            "note": s.note,
            "created_at": s.created_at
        } for s in sales
    ]


@router.post("/{sale_id}/void")
def void_sale(
    sale_id: int,
    data: LotteryVoidRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    sale = db.query(LotterySale).filter(LotterySale.id == sale_id).first()
    if not sale:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    if current_user.organization_id and sale.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado")
    sale.status = "void"
    sale.void_reason = data.reason
    db.commit()
    return {"message": "Venta anulada"}


@router.post("/tickets")
def create_ticket(
    data: LotteryTicketCreate = Depends(get_ticket_data),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "collector", "agent")),
    schedule: LotteryDrawSchedule = Depends(validate_lottery_cutoff)
):
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Monto inválido")

    client = db.query(Client).filter(Client.id == data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.organization_id and client.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado para este cliente")

    if data.gps_lat is None or data.gps_lng is None:
        raise HTTPException(status_code=400, detail="GPS requerido para emitir ticket")

    try:
        numbers = LotteryService.parse_numbers(data.numbers)
        LotteryService.validar_apuesta(data.bet_type, numbers)
        payout_expected = LotteryService.calcular_pago_esperado(data.bet_type, data.amount)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    payment_method = (data.payment_method or "cash").lower()
    if payment_method not in ["cash", "credito"]:
        raise HTTPException(status_code=400, detail="Metodo de pago inválido")

    cash_applied = 0.0
    credit_applied = 0.0
    batch_id = None
    credit_loan_id = None

    if payment_method == "cash":
        try:
            batch_id = LotteryService.aplicar_control_caja(
                db=db,
                rutero_id=current_user.id,
                amount=data.amount,
                batch_date=date.today()
            )
            cash_applied = data.amount
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    else:
        if not LotteryService.puede_jugar_credito(db, data.client_id):
            raise HTTPException(status_code=400, detail="Cliente con atraso > 3 dias")
        credit_applied = data.amount
        if data.credit_loan_id:
            loan = db.query(Loan).filter(Loan.id == data.credit_loan_id).first()
            if not loan or loan.client_id != data.client_id:
                raise HTTPException(status_code=400, detail="Prestamo inválido para credito")
            credit_loan_id = loan.id
        else:
            loan = db.query(Loan).filter(
                Loan.client_id == data.client_id,
                Loan.estado.in_(["activo", "atrasado", "vencido", "en_cobro"])
            ).order_by(Loan.dias_mora.asc()).first()
            if not loan:
                raise HTTPException(status_code=400, detail="Cliente sin prestamo activo para credito")
            credit_loan_id = loan.id

    draw_date = data.draw_date or date.today()
    draw_time = schedule.draw_time if schedule else data.draw_time

    ticket = LotteryTicket(
        organization_id=current_user.organization_id,
        client_id=data.client_id,
        collector_id=current_user.id,
        draw_schedule_id=schedule.id if schedule else None,
        batch_id=batch_id,
        credit_loan_id=credit_loan_id,
        lottery_name=data.lottery_name,
        draw_date=draw_date,
        draw_time=draw_time,
        bet_type=data.bet_type,
        numbers="-".join(numbers),
        amount=data.amount,
        payout_expected=payout_expected,
        payment_method=payment_method,
        cash_applied=cash_applied,
        credit_applied=credit_applied,
        status="pending",
        ticket_number=LotteryService.generar_ticket_number(),
        gps_lat=data.gps_lat,
        gps_lng=data.gps_lng,
        gps_accuracy=data.gps_accuracy,
        gps_captured_at=datetime.utcnow(),
        note=data.note
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    receipt_channel = None
    receipt_status = None
    receipt_error = None

    if data.send_receipt:
        receipt_channel, receipt_status, receipt_error = LotteryService.enviar_ticket(db, ticket, client)
        ticket.receipt_channel = receipt_channel
        ticket.receipt_status = receipt_status
        ticket.receipt_error = receipt_error
        ticket.receipt_sent_at = datetime.utcnow()
        db.commit()

    escpos = LotteryService.generar_escpos(ticket, client)

    return {
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "payout_expected": ticket.payout_expected,
        "receipt_status": ticket.receipt_status,
        "escpos": escpos
    }


@router.get("/tickets")
def list_tickets(
    on_date: Optional[date] = None,
    client_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "collector", "agent"))
):
    q = db.query(LotteryTicket)
    if current_user.organization_id:
        q = q.filter(LotteryTicket.organization_id == current_user.organization_id)
    if on_date:
        q = q.filter(LotteryTicket.draw_date == on_date)
    if client_id:
        q = q.filter(LotteryTicket.client_id == client_id)

    tickets = q.order_by(LotteryTicket.created_at.desc()).limit(200).all()

    return [
        {
            "id": t.id,
            "ticket_number": t.ticket_number,
            "lottery_name": t.lottery_name,
            "bet_type": t.bet_type,
            "numbers": t.numbers,
            "amount": t.amount,
            "payout_expected": t.payout_expected,
            "status": t.status,
            "draw_date": t.draw_date,
            "draw_time": t.draw_time,
            "payment_method": t.payment_method,
            "receipt_status": t.receipt_status,
            "created_at": t.created_at
        } for t in tickets
    ]
