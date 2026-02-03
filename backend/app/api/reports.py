from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, datetime, timedelta
from fastapi.responses import Response
import csv
import io

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.client import Client
from app.models.loan import Loan
from app.models.payment import Payment, PaymentSchedule
from app.models.payment_void import PaymentVoid
from app.models.mora import Mora
from app.models.crypto import CryptoQuote
from app.models.exchange import ExchangeTransaction
from app.models.conversation import HumanQueue
from app.models.batch import DailyBatch, BatchHandoff, RouteAssignment, ClientContactLog
from app.models.cash_variance import CashVariance
from app.models.dispute import PaymentDispute, RuteroHold
from app.models.receipt_delivery import ReceiptDelivery
from app.models.expense import RouteExpense
from app.services.mora_service import MoraService
from app.services.scoring_service import ScoringService
from app.services.whatsapp_service import WhatsAppService

router = APIRouter()


@router.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene datos para el dashboard principal"""
    today = date.today()

    # Clientes
    total_clients = db.query(Client).filter(Client.activo == True).count()
    new_clients_today = db.query(Client).filter(
        Client.fecha_registro >= datetime.combine(today, datetime.min.time())
    ).count()

    # Préstamos
    loans_active = db.query(Loan).filter(Loan.estado == 'activo').count()
    loans_overdue = db.query(Loan).filter(
        Loan.estado.in_(['vencido', 'en_cobro'])
    ).count()
    loans_total_amount = db.query(func.sum(Loan.monto)).filter(
        Loan.estado.in_(['activo', 'atrasado'])
    ).scalar() or 0

    # Pagos hoy
    voided = db.query(PaymentVoid.payment_id).subquery()
    payments_today = db.query(Payment).filter(
        Payment.fecha_pago >= datetime.combine(today, datetime.min.time()),
        ~Payment.id.in_(voided)
    ).all()
    collected_today = sum(p.monto for p in payments_today)

    # Cuotas que vencen hoy
    due_today = db.query(PaymentSchedule).filter(
        PaymentSchedule.fecha_vencimiento == today,
        PaymentSchedule.pagado == False
    ).count()

    # Mora total pendiente
    mora_total = db.query(func.sum(Loan.mora_acumulada - Loan.mora_pagada)).filter(
        Loan.estado.in_(['vencido', 'en_cobro'])
    ).scalar() or 0

    # Cola de atención
    queue_pending = db.query(HumanQueue).filter(HumanQueue.status == 'pending').count()

    # Crypto hoy
    crypto_today = db.query(CryptoQuote).filter(
        CryptoQuote.fecha >= datetime.combine(today, datetime.min.time())
    ).all()
    crypto_volume = sum(c.monto_dop for c in crypto_today)

    # Cambio de divisas hoy
    exchange_today = db.query(ExchangeTransaction).filter(
        ExchangeTransaction.created_at >= datetime.combine(today, datetime.min.time())
    ).all()
    exchange_ganancia = sum(e.ganancia_dop for e in exchange_today)
    exchange_volume = sum(e.monto_usd for e in exchange_today)

    return {
        'fecha': today.isoformat(),
        'clientes': {
            'total': total_clients,
            'nuevos_hoy': new_clients_today
        },
        'prestamos': {
            'activos': loans_active,
            'vencidos': loans_overdue,
            'monto_activo': loans_total_amount
        },
        'cobranza': {
            'recaudado_hoy': collected_today,
            'pagos_hoy': len(payments_today),
            'vencen_hoy': due_today,
            'mora_pendiente': mora_total
        },
        'atencion': {
            'en_cola': queue_pending
        },
        'crypto': {
            'cotizaciones_hoy': len(crypto_today),
            'volumen_hoy': crypto_volume
        },
        'exchange': {
            'operaciones_hoy': len(exchange_today),
            'volumen_usd': exchange_volume,
            'ganancia_hoy': exchange_ganancia
        }
    }


@router.get("/loans-summary")
def get_loans_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene resumen de préstamos"""
    # Por estado
    by_status = db.query(
        Loan.estado,
        func.count(Loan.id).label('cantidad'),
        func.sum(Loan.monto).label('monto')
    ).group_by(Loan.estado).all()

    # Por frecuencia
    by_freq = db.query(
        Loan.frecuencia,
        func.count(Loan.id).label('cantidad'),
        func.sum(Loan.monto).label('monto')
    ).filter(Loan.estado.in_(['activo', 'atrasado'])).group_by(Loan.frecuencia).all()

    # Total a recuperar
    total_por_cobrar = db.query(
        func.sum(Loan.total_pagar - Loan.monto_pagado)
    ).filter(Loan.estado.in_(['activo', 'atrasado', 'vencido', 'en_cobro'])).scalar() or 0

    return {
        'por_estado': [{
            'estado': s.estado,
            'cantidad': s.cantidad,
            'monto': s.monto or 0
        } for s in by_status],
        'por_frecuencia': [{
            'frecuencia': f.frecuencia,
            'cantidad': f.cantidad,
            'monto': f.monto or 0
        } for f in by_freq],
        'total_por_cobrar': total_por_cobrar
    }


@router.get("/mora-report")
def get_mora_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene reporte de moras"""
    voided = db.query(PaymentVoid.payment_id).subquery()
    loans_with_mora = MoraService.get_loans_with_mora(db)

    # Total mora pendiente
    total_mora = sum(l['mora_pendiente'] for l in loans_with_mora)

    # Mora cobrada este mes
    first_of_month = date.today().replace(day=1)
    mora_cobrada = db.query(func.sum(Payment.monto_mora)).filter(
        Payment.fecha_pago >= datetime.combine(first_of_month, datetime.min.time()),
        Payment.monto_mora > 0,
        ~Payment.id.in_(voided)
    ).scalar() or 0

    return {
        'prestamos_con_mora': len(loans_with_mora),
        'mora_pendiente_total': total_mora,
        'mora_cobrada_mes': mora_cobrada,
        'detalle': loans_with_mora
    }


@router.get("/earnings")
def get_earnings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene reporte de ganancias"""
    voided = db.query(PaymentVoid.payment_id).subquery()
    # Intereses de préstamos pagados
    loans_paid = db.query(Loan).filter(Loan.estado == 'pagado').all()
    earnings_interest = sum(l.interes_total for l in loans_paid)

    # Mora cobrada
    earnings_mora = db.query(func.sum(Mora.monto_mora)).filter(
        Mora.pagada == True
    ).scalar() or 0

    # Crypto
    earnings_crypto = db.query(func.sum(CryptoQuote.ganancia_dop)).scalar() or 0

    # Exchange (Cambio de divisas)
    earnings_exchange = db.query(func.sum(ExchangeTransaction.ganancia_dop)).scalar() or 0

    # Este mes
    first_of_month = date.today().replace(day=1)

    payments_month = db.query(Payment).filter(
        Payment.fecha_pago >= datetime.combine(first_of_month, datetime.min.time()),
        ~Payment.id.in_(voided)
    ).all()

    collected_month = sum(p.monto for p in payments_month)
    mora_month = sum(p.monto_mora for p in payments_month)

    # Exchange este mes
    exchange_month = db.query(func.sum(ExchangeTransaction.ganancia_dop)).filter(
        ExchangeTransaction.created_at >= datetime.combine(first_of_month, datetime.min.time())
    ).scalar() or 0

    return {
        'totales': {
            'intereses': earnings_interest,
            'mora': earnings_mora,
            'crypto': earnings_crypto,
            'exchange': earnings_exchange,
            'total': earnings_interest + earnings_mora + earnings_crypto + earnings_exchange
        },
        'este_mes': {
            'recaudado': collected_month,
            'mora': mora_month,
            'exchange': exchange_month
        }
    }


@router.get("/collection-performance")
def get_collection_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene métricas de rendimiento de cobranza"""
    today = date.today()

    # Cuotas que vencieron en los últimos 30 días
    thirty_days_ago = today - timedelta(days=30)

    due_last_30 = db.query(PaymentSchedule).filter(
        PaymentSchedule.fecha_vencimiento >= thirty_days_ago,
        PaymentSchedule.fecha_vencimiento < today
    ).all()

    paid_on_time = len([d for d in due_last_30 if d.pagado and d.fecha_pago and d.fecha_pago <= d.fecha_vencimiento])
    paid_late = len([d for d in due_last_30 if d.pagado and d.fecha_pago and d.fecha_pago > d.fecha_vencimiento])
    not_paid = len([d for d in due_last_30 if not d.pagado])

    total = len(due_last_30)
    rate = (paid_on_time / total * 100) if total > 0 else 0

    return {
        'periodo': '30 días',
        'cuotas_vencidas': total,
        'pagadas_a_tiempo': paid_on_time,
        'pagadas_con_atraso': paid_late,
        'no_pagadas': not_paid,
        'tasa_recuperacion': round(rate, 2)
    }


@router.get("/client-scores")
def get_client_scores(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene distribución de scores de clientes"""
    return ScoringService.get_score_distribution(db)


@router.get("/attention-stats")
def get_attention_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene estadísticas de atención al cliente"""
    stats = WhatsAppService.get_queue_stats(db)
    messages = WhatsAppService.get_messages_today(db)

    # Tiempo promedio de resolución hoy
    today = date.today()
    closed_today = db.query(HumanQueue).filter(
        HumanQueue.status == 'closed',
        HumanQueue.closed_at >= datetime.combine(today, datetime.min.time())
    ).all()

    avg_resolution_time = 0
    if closed_today:
        times = []
        for c in closed_today:
            if c.taken_at and c.closed_at:
                delta = (c.closed_at - c.taken_at).total_seconds() / 60
                times.append(delta)
        if times:
            avg_resolution_time = sum(times) / len(times)

    return {
        **stats,
        'mensajes_hoy': messages,
        'tiempo_resolucion_promedio': round(avg_resolution_time, 1)
    }


@router.get("/supervisor-dashboard")
def get_supervisor_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Dashboard de supervisor para control de rutas y riesgos"""
    if current_user.role not in ["supervisor", "admin", "super_admin"]:
        return {"detail": "No autorizado"}

    today = date.today()

    # Routes
    assigned_clients = db.query(RouteAssignment).filter(RouteAssignment.active == True).count()
    assigned_ruteros = db.query(RouteAssignment.rutero_id).filter(
        RouteAssignment.active == True
    ).distinct().count()

    contacted_today = db.query(ClientContactLog.client_id).filter(
        ClientContactLog.contact_date == today
    ).distinct().count()

    missing_contacts = max(0, assigned_clients - contacted_today)

    # Batches
    batches_today = db.query(DailyBatch).filter(
        DailyBatch.batch_date == today
    ).all()

    status_counts = {
        "open": 0,
        "submitted": 0,
        "approved": 0,
        "handed_off": 0,
        "closed": 0
    }
    total_collected = 0
    for b in batches_today:
        status_counts[b.status] = status_counts.get(b.status, 0) + 1
        total_collected += b.total_collected or 0

    # Handoffs
    handoff_pending = db.query(BatchHandoff).join(DailyBatch).filter(
        DailyBatch.batch_date == today,
        BatchHandoff.status.in_(["pending", "blocked"])
    ).count()

    # Variances
    variances = db.query(CashVariance).filter(
        CashVariance.batch_date == today
    ).all()
    variance_count = len(variances)
    variance_total = sum(abs(v.variance_amount) for v in variances)

    # Disputes / holds
    disputes_open = db.query(PaymentDispute).filter(
        PaymentDispute.status.in_(["open", "investigating"])
    ).count()
    holds_active = db.query(RuteroHold).filter(RuteroHold.status == "active").count()

    # Phone update needed
    phone_update_required = db.query(Client).filter(Client.phone_update_required == True).count()

    # Expenses today
    expenses_today = db.query(RouteExpense).filter(
        RouteExpense.created_at >= datetime.combine(today, datetime.min.time())
    ).all()
    expenses_total = sum(e.amount for e in expenses_today)
    expenses_pending = len([e for e in expenses_today if e.status == "pending"])

    # Receipt delivery issues today
    delivery_failed = db.query(ReceiptDelivery).filter(
        ReceiptDelivery.created_at >= datetime.combine(today, datetime.min.time()),
        ReceiptDelivery.status == "failed"
    ).count()
    delivery_unconfirmed = db.query(ReceiptDelivery).filter(
        ReceiptDelivery.created_at >= datetime.combine(today, datetime.min.time()),
        ReceiptDelivery.status == "unconfirmed"
    ).count()

    return {
        "fecha": today.isoformat(),
        "rutas": {
            "ruteros_asignados": assigned_ruteros,
            "clientes_asignados": assigned_clients,
            "contactados_hoy": contacted_today,
            "faltan_contactar": missing_contacts
        },
        "batches": {
            "total_hoy": len(batches_today),
            "por_estado": status_counts,
            "monto_total": round(total_collected, 2),
            "handoffs_pendientes": handoff_pending,
            "lista": [
                {
                    "id": b.id,
                    "rutero_id": b.rutero_id,
                    "driver_id": b.driver_id,
                    "status": b.status,
                    "total_collected": b.total_collected,
                    "total_payments": b.total_payments
                } for b in batches_today
            ]
        },
        "variaciones_efectivo": {
            "cantidad": variance_count,
            "monto_total": round(variance_total, 2)
        },
        "disputas": {
            "abiertas": disputes_open,
            "ruteros_en_hold": holds_active
        },
        "entregas_recibo": {
            "fallidas": delivery_failed,
            "no_confirmadas": delivery_unconfirmed
        },
        "gastos": {
            "total_hoy": round(expenses_total, 2),
            "pendientes": expenses_pending
        },
        "clientes": {
            "telefono_actualizar": phone_update_required
        }
    }


@router.get("/daily-close-csv")
def export_daily_close_csv(
    on_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role not in ["supervisor", "admin", "super_admin"]:
        raise HTTPException(status_code=403, detail="No autorizado")

    batches = db.query(DailyBatch).filter(DailyBatch.batch_date == on_date).all()
    variances = db.query(CashVariance).filter(CashVariance.batch_date == on_date).all()
    total_variance = sum(v.variance_amount for v in variances)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["tipo", "fecha", "total_batches", "total_collected", "total_variance"])
    writer.writerow(["SUMMARY", on_date.isoformat(), len(batches), sum(b.total_collected or 0 for b in batches), total_variance])
    writer.writerow([])
    writer.writerow([
        "batch_id",
        "rutero_id",
        "driver_id",
        "status",
        "total_collected",
        "total_payments",
        "handoff_status"
    ])

    for b in batches:
        handoff_status = b.handoff.status if b.handoff else "pending"
        writer.writerow([
            b.id,
            b.rutero_id,
            b.driver_id,
            b.status,
            b.total_collected or 0,
            b.total_payments or 0,
            handoff_status
        ])

    csv_data = output.getvalue()
    output.close()

    filename = f"daily_close_{on_date.isoformat()}.csv"
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
