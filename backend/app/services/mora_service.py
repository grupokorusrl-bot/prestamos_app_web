from datetime import date, timedelta
from typing import Dict, List
from sqlalchemy.orm import Session
from app.models.loan import Loan
from app.models.payment import PaymentSchedule
from app.models.mora import Mora
from app.models.client import Client
from app.core.config import settings

class MoraService:
    """Servicio para gestión de moras"""

    MORA_RATE = settings.MORA_RATE  # 10%
    GRACE_DAYS = settings.MORA_GRACE_DAYS  # 2 días

    @staticmethod
    def calculate_mora(db: Session, loan_id: int) -> Dict:
        """
        Calcula mora de un préstamo.
        Mora se aplica desde el día 3 de atraso (después de 2 días de gracia).
        Mora = 10% del monto de la cuota vencida.
        """
        today = date.today()

        # Obtener cuotas vencidas no pagadas
        cuotas_vencidas = db.query(PaymentSchedule).filter(
            PaymentSchedule.loan_id == loan_id,
            PaymentSchedule.pagado == False,
            PaymentSchedule.fecha_vencimiento < today
        ).order_by(PaymentSchedule.numero_cuota).all()

        total_cuotas_vencidas = 0.0
        mora_total = 0.0
        mora_pendiente = 0.0
        detalle = []

        for cuota in cuotas_vencidas:
            dias_atraso = (today - cuota.fecha_vencimiento).days
            total_cuotas_vencidas += cuota.monto

            # Verificar si ya tiene mora aplicada
            if cuota.mora_aplicada:
                mora_total += cuota.monto_mora
                detalle.append({
                    'cuota_id': cuota.id,
                    'numero_cuota': cuota.numero_cuota,
                    'fecha_vencimiento': cuota.fecha_vencimiento.isoformat(),
                    'monto_cuota': cuota.monto,
                    'dias_atraso': dias_atraso,
                    'mora': cuota.monto_mora,
                    'estado': 'mora_aplicada'
                })
            elif dias_atraso > MoraService.GRACE_DAYS:
                # Elegible para mora
                mora = round(cuota.monto * MoraService.MORA_RATE, 2)
                mora_pendiente += mora
                detalle.append({
                    'cuota_id': cuota.id,
                    'numero_cuota': cuota.numero_cuota,
                    'fecha_vencimiento': cuota.fecha_vencimiento.isoformat(),
                    'monto_cuota': cuota.monto,
                    'dias_atraso': dias_atraso,
                    'mora': mora,
                    'estado': 'pendiente_aplicar'
                })
            else:
                # En período de gracia
                detalle.append({
                    'cuota_id': cuota.id,
                    'numero_cuota': cuota.numero_cuota,
                    'fecha_vencimiento': cuota.fecha_vencimiento.isoformat(),
                    'monto_cuota': cuota.monto,
                    'dias_atraso': dias_atraso,
                    'mora': 0,
                    'estado': 'en_gracia'
                })

        # Obtener cuotas pendientes (no vencidas)
        cuotas_pendientes = db.query(PaymentSchedule).filter(
            PaymentSchedule.loan_id == loan_id,
            PaymentSchedule.pagado == False,
            PaymentSchedule.fecha_vencimiento >= today
        ).all()

        total_pendientes = sum(c.monto for c in cuotas_pendientes)

        return {
            'cuotas_vencidas': round(total_cuotas_vencidas, 2),
            'mora_aplicada': round(mora_total, 2),
            'mora_pendiente': round(mora_pendiente, 2),
            'mora_total': round(mora_total + mora_pendiente, 2),
            'cuotas_pendientes': round(total_pendientes, 2),
            'deuda_total': round(total_cuotas_vencidas + mora_total + mora_pendiente + total_pendientes, 2),
            'detalle': detalle
        }

    @staticmethod
    def apply_mora(db: Session, loan_id: int) -> Dict:
        """Aplica mora a cuotas elegibles"""
        today = date.today()
        limit_date = today - timedelta(days=MoraService.GRACE_DAYS + 1)

        # Obtener cuotas elegibles para mora
        cuotas = db.query(PaymentSchedule).filter(
            PaymentSchedule.loan_id == loan_id,
            PaymentSchedule.pagado == False,
            PaymentSchedule.fecha_vencimiento <= limit_date,
            PaymentSchedule.mora_aplicada == False
        ).all()

        moras_aplicadas = []

        for cuota in cuotas:
            dias_atraso = (today - cuota.fecha_vencimiento).days
            monto_mora = round(cuota.monto * MoraService.MORA_RATE, 2)

            # Actualizar cuota
            cuota.mora_aplicada = True
            cuota.monto_mora = monto_mora
            cuota.dias_atraso = dias_atraso

            # Crear registro de mora
            mora = Mora(
                loan_id=loan_id,
                schedule_id=cuota.id,
                cuota_numero=cuota.numero_cuota,
                monto_cuota=cuota.monto,
                porcentaje_mora=MoraService.MORA_RATE,
                monto_mora=monto_mora,
                dias_atraso=dias_atraso
            )
            db.add(mora)

            moras_aplicadas.append({
                'cuota': cuota.numero_cuota,
                'monto_mora': monto_mora
            })

        if moras_aplicadas:
            # Actualizar préstamo
            loan = db.query(Loan).filter(Loan.id == loan_id).first()
            if loan:
                loan.mora_acumulada += sum(m['monto_mora'] for m in moras_aplicadas)
                loan.estado = 'vencido'

                # Actualizar cliente
                loan.client.prestamos_mora += 1
                loan.client.dias_mora_acumulados += max(m['monto_mora'] for m in moras_aplicadas) if moras_aplicadas else 0

            db.commit()

        return {
            'loan_id': loan_id,
            'moras_aplicadas': len(moras_aplicadas),
            'total_mora_nueva': sum(m['monto_mora'] for m in moras_aplicadas),
            'detalle': moras_aplicadas
        }

    @staticmethod
    def process_all_pending(db: Session) -> Dict:
        """Procesa moras pendientes de todos los préstamos"""
        today = date.today()
        limit_date = today - timedelta(days=MoraService.GRACE_DAYS + 1)

        # Obtener préstamos con cuotas elegibles para mora
        loans_with_pending = db.query(PaymentSchedule.loan_id).filter(
            PaymentSchedule.pagado == False,
            PaymentSchedule.fecha_vencimiento <= limit_date,
            PaymentSchedule.mora_aplicada == False
        ).distinct().all()

        results = []
        total_moras = 0

        for (loan_id,) in loans_with_pending:
            result = MoraService.apply_mora(db, loan_id)
            if result['moras_aplicadas'] > 0:
                loan = db.query(Loan).filter(Loan.id == loan_id).first()
                results.append({
                    'loan_id': loan_id,
                    'cliente': f"{loan.client.nombre} {loan.client.apellido}",
                    'moras': result['moras_aplicadas'],
                    'monto': result['total_mora_nueva']
                })
                total_moras += result['total_mora_nueva']

        return {
            'prestamos_procesados': len(results),
            'total_moras_aplicadas': round(total_moras, 2),
            'detalle': results
        }

    @staticmethod
    def get_loans_with_mora(db: Session) -> List[Dict]:
        """Obtiene préstamos con mora activa"""
        loans = db.query(Loan).filter(
            Loan.estado.in_(['vencido', 'en_cobro']),
            Loan.mora_acumulada > 0
        ).all()

        result = []
        for loan in loans:
            mora_pendiente = loan.mora_acumulada - loan.mora_pagada
            if mora_pendiente > 0:
                result.append({
                    'loan_id': loan.id,
                    'client_id': loan.client_id,
                    'cliente': f"{loan.client.nombre} {loan.client.apellido}",
                    'telefono': loan.client.telefono,
                    'monto_prestamo': loan.monto,
                    'mora_pendiente': round(mora_pendiente, 2),
                    'estado': loan.estado
                })

        return result

    @staticmethod
    def get_mora_history(db: Session, loan_id: int) -> List[Dict]:
        """Obtiene historial de moras de un préstamo"""
        moras = db.query(Mora).filter(
            Mora.loan_id == loan_id
        ).order_by(Mora.cuota_numero).all()

        return [{
            'id': m.id,
            'cuota': m.cuota_numero,
            'monto_cuota': m.monto_cuota,
            'monto_mora': m.monto_mora,
            'dias_atraso': m.dias_atraso,
            'fecha_aplicada': m.fecha_aplicada.isoformat() if m.fecha_aplicada else None,
            'pagada': m.pagada,
            'fecha_pago': m.fecha_pago.isoformat() if m.fecha_pago else None
        } for m in moras]
