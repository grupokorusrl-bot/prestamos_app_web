from datetime import date, timedelta
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.loan import Loan, LoanConfig
from app.models.payment import Payment, PaymentSchedule
from app.models.client import Client


class LoanService:
    """Servicio para gestión de préstamos - Fácil para el administrador"""

    # Configuración por defecto (se puede modificar desde la DB)
    DEFAULT_CONFIG = {
        'diaria': {
            'tasa': 0.03,        # 3%
            'periodos': 60,       # 60 días
            'descripcion': '3% diario por 60 días'
        },
        'semanal': {
            'tasa': 0.05,        # 5%
            'periodos': 8,        # 8 semanas
            'descripcion': '5% semanal por 8 semanas'
        },
        'quincenal': {
            'tasa': 0.08,        # 8%
            'periodos': 6,        # 6 quincenas (3 meses)
            'descripcion': '8% quincenal por 6 quincenas'
        },
        'mensual': {
            'tasa': 0.10,        # 10%
            'periodos': 12,       # 12 meses
            'descripcion': '10% mensual por 12 meses'
        }
    }

    @staticmethod
    def get_config(db: Session) -> LoanConfig:
        """Obtiene o crea la configuración de préstamos"""
        config = db.query(LoanConfig).filter(LoanConfig.activo == True).first()
        if not config:
            config = LoanConfig()
            db.add(config)
            db.commit()
            db.refresh(config)
        return config

    @staticmethod
    def get_frecuencia_config(db: Session, frecuencia: str) -> Dict:
        """Obtiene configuración de una frecuencia desde la DB"""
        config = LoanService.get_config(db)

        configs = {
            'diaria': {
                'tasa': config.tasa_diaria / 100,  # Convertir a decimal
                'periodos': config.periodos_diarios,
                'descripcion': f'{config.tasa_diaria}% diario por {config.periodos_diarios} días'
            },
            'semanal': {
                'tasa': config.tasa_semanal / 100,
                'periodos': config.periodos_semanales,
                'descripcion': f'{config.tasa_semanal}% semanal por {config.periodos_semanales} semanas'
            },
            'quincenal': {
                'tasa': config.tasa_quincenal / 100,
                'periodos': config.periodos_quincenales,
                'descripcion': f'{config.tasa_quincenal}% quincenal por {config.periodos_quincenales} quincenas'
            },
            'mensual': {
                'tasa': config.tasa_mensual / 100,
                'periodos': config.periodos_mensuales,
                'descripcion': f'{config.tasa_mensual}% mensual por {config.periodos_mensuales} meses'
            }
        }

        return configs.get(frecuencia, LoanService.DEFAULT_CONFIG.get(frecuencia))

    @staticmethod
    def calculate(
        db: Session,
        monto: float,
        frecuencia: str,
        periodos: int = None,
        tasa: float = None
    ) -> Dict:
        """
        Calcula préstamo con interés SIMPLE.
        El admin puede personalizar tasa y períodos, o usar los valores por defecto.
        """
        frecuencias_validas = ['diaria', 'semanal', 'quincenal', 'mensual']
        if frecuencia not in frecuencias_validas:
            return {"error": f"Frecuencia inválida. Use: {', '.join(frecuencias_validas)}"}

        # Obtener configuración
        config = LoanService.get_frecuencia_config(db, frecuencia)

        # Usar valores personalizados o por defecto
        tasa_final = tasa / 100 if tasa is not None else config['tasa']
        periodos_final = periodos if periodos is not None else config['periodos']

        # Cálculo con interés simple
        interes_total = monto * tasa_final * periodos_final
        total_pagar = monto + interes_total
        cuota = total_pagar / periodos_final
        ganancia = interes_total

        return {
            'monto': round(monto, 2),
            'frecuencia': frecuencia,
            'tasa_interes': tasa_final,
            'tasa_porcentaje': f"{round(tasa_final * 100, 1)}%",
            'periodos': periodos_final,
            'interes_total': round(interes_total, 2),
            'total_pagar': round(total_pagar, 2),
            'cuota': round(cuota, 2),
            'ganancia': round(ganancia, 2),
            'descripcion': f"{round(tasa_final * 100, 1)}% {frecuencia} por {periodos_final} cuotas"
        }

    @staticmethod
    def get_available_frequencies(db: Session) -> List[Dict]:
        """Retorna las frecuencias disponibles con sus configuraciones"""
        config = LoanService.get_config(db)

        return [
            {
                'id': 'diaria',
                'nombre': 'Diario',
                'tasa': config.tasa_diaria,
                'periodos': config.periodos_diarios,
                'descripcion': f'{config.tasa_diaria}% por {config.periodos_diarios} días'
            },
            {
                'id': 'semanal',
                'nombre': 'Semanal',
                'tasa': config.tasa_semanal,
                'periodos': config.periodos_semanales,
                'descripcion': f'{config.tasa_semanal}% por {config.periodos_semanales} semanas'
            },
            {
                'id': 'quincenal',
                'nombre': 'Quincenal',
                'tasa': config.tasa_quincenal,
                'periodos': config.periodos_quincenales,
                'descripcion': f'{config.tasa_quincenal}% por {config.periodos_quincenales} quincenas'
            },
            {
                'id': 'mensual',
                'nombre': 'Mensual',
                'tasa': config.tasa_mensual,
                'periodos': config.periodos_mensuales,
                'descripcion': f'{config.tasa_mensual}% por {config.periodos_mensuales} meses'
            }
        ]

    @staticmethod
    def create_loan(
        db: Session,
        client_id: int,
        monto: float,
        frecuencia: str,
        user_id: int = None,
        fecha_inicio: date = None,
        tipo_prestamo: str = "consumo",
        periodos: int = None,
        tasa: float = None,
        mora_tasa: float = None,
        mora_dias_gracia: int = None,
        notas: str = None
    ) -> Dict:
        """Crea un nuevo préstamo con opciones personalizables"""
        # Verificar cliente
        client = db.query(Client).filter(Client.id == client_id).first()
        if not client:
            return {"success": False, "error": "Cliente no encontrado"}

        if not client.activo:
            return {"success": False, "error": "Cliente inactivo"}

        if client.bloqueado:
            return {"success": False, "error": f"Cliente bloqueado: {client.motivo_bloqueo}"}

        if not client.cedula_verificada or client.cedula_verification_status != "verified":
            return {"success": False, "error": "Cédula pendiente de verificación DGII"}

        # Verificar referencias mínimas
        if len(client.references) < 2:
            return {"success": False, "error": "El cliente necesita mínimo 2 referencias"}

        # Verificar préstamos vencidos
        prestamos_vencidos = db.query(Loan).filter(
            Loan.client_id == client_id,
            Loan.estado.in_(['vencido', 'en_cobro'])
        ).count()

        if prestamos_vencidos > 0:
            return {"success": False, "error": "El cliente tiene préstamos vencidos"}

        # Obtener configuración por defecto
        loan_config = LoanService.get_config(db)

        # Calcular
        calc = LoanService.calculate(db, monto, frecuencia, periodos, tasa)
        if 'error' in calc:
            return {"success": False, "error": calc['error']}

        # Fechas
        if fecha_inicio is None:
            fecha_inicio = date.today()

        # Calcular fecha fin según frecuencia
        dias_map = {
            'diaria': 1,
            'semanal': 7,
            'quincenal': 14,
            'mensual': 30
        }
        dias_por_periodo = dias_map.get(frecuencia, 1)
        fecha_fin = fecha_inicio + timedelta(days=calc['periodos'] * dias_por_periodo)

        # Crear préstamo
        loan = Loan(
            client_id=client_id,
            created_by=user_id,
            tipo_prestamo=tipo_prestamo,
            monto=calc['monto'],
            tasa_interes=calc['tasa_interes'],
            frecuencia=frecuencia,
            periodos=calc['periodos'],
            cuota=calc['cuota'],
            interes_total=calc['interes_total'],
            total_pagar=calc['total_pagar'],
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            estado='activo',
            # Mora personalizada o por defecto
            mora_tasa=mora_tasa if mora_tasa is not None else loan_config.mora_tasa_default,
            mora_dias_gracia=mora_dias_gracia if mora_dias_gracia is not None else loan_config.mora_dias_gracia_default,
            notas=notas
        )

        db.add(loan)
        db.flush()

        # Crear calendario de pagos
        LoanService.create_schedule(db, loan.id, calc['cuota'], calc['periodos'], frecuencia, fecha_inicio)

        # Actualizar estadísticas del cliente
        client.total_prestamos += 1
        client.ultima_actividad = date.today()

        db.commit()
        db.refresh(loan)

        return {
            "success": True,
            "loan_id": loan.id,
            "details": calc,
            "fecha_inicio": fecha_inicio.isoformat(),
            "fecha_fin": fecha_fin.isoformat(),
            "mora_config": {
                "tasa": loan.mora_tasa,
                "dias_gracia": loan.mora_dias_gracia
            }
        }

    @staticmethod
    def create_schedule(
        db: Session,
        loan_id: int,
        cuota: float,
        periodos: int,
        frecuencia: str,
        fecha_inicio: date
    ):
        """Crea el calendario de pagos según frecuencia"""
        dias_map = {
            'diaria': 1,
            'semanal': 7,
            'quincenal': 14,
            'mensual': 30
        }
        dias = dias_map.get(frecuencia, 1)

        for i in range(1, periodos + 1):
            fecha_vencimiento = fecha_inicio + timedelta(days=i * dias)

            schedule = PaymentSchedule(
                loan_id=loan_id,
                numero_cuota=i,
                fecha_vencimiento=fecha_vencimiento,
                monto=cuota
            )
            db.add(schedule)

    @staticmethod
    def update_config(
        db: Session,
        user_id: int = None,
        **kwargs
    ) -> LoanConfig:
        """Actualiza la configuración de préstamos"""
        config = LoanService.get_config(db)

        # Actualizar solo los campos proporcionados
        fields = [
            'tasa_diaria', 'tasa_semanal', 'tasa_quincenal', 'tasa_mensual',
            'periodos_diarios', 'periodos_semanales', 'periodos_quincenales', 'periodos_mensuales',
            'mora_tasa_default', 'mora_dias_gracia_default',
            'monto_minimo', 'monto_maximo'
        ]

        for field in fields:
            if field in kwargs and kwargs[field] is not None:
                setattr(config, field, kwargs[field])

        if user_id:
            config.updated_by = user_id

        db.commit()
        db.refresh(config)

        return config

    @staticmethod
    def register_payment(
        db: Session,
        loan_id: int,
        monto: float,
        metodo: str = "efectivo",
        user_id: int = None,
        referencia: str = None,
        gps_lat: float = None,
        gps_lng: float = None,
        gps_accuracy: float = None,
        gps_note: str = None,
        source: str = "online",
        notas: str = None
    ) -> Dict:
        """Registra un pago"""
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        if not loan:
            return {"success": False, "error": "Préstamo no encontrado"}

        # Obtener cuotas pendientes ordenadas
        cuotas_pendientes = db.query(PaymentSchedule).filter(
            PaymentSchedule.loan_id == loan_id,
            PaymentSchedule.pagado == False
        ).order_by(PaymentSchedule.numero_cuota).all()

        if not cuotas_pendientes:
            return {"success": False, "error": "No hay cuotas pendientes"}

        monto_restante = monto
        cuotas_pagadas = []
        cuotas_pagadas_objs = []
        total_mora_pagada = 0

        for cuota in cuotas_pendientes:
            if monto_restante <= 0:
                break

            # Total de la cuota incluyendo mora
            total_cuota = cuota.monto + (cuota.monto_mora or 0)

            if monto_restante >= total_cuota:
                cuota.pagado = True
                cuota.fecha_pago = date.today()
                cuota.monto_pagado = total_cuota

                cuotas_pagadas.append(cuota.numero_cuota)
                cuotas_pagadas_objs.append(cuota)

                if cuota.monto_mora:
                    total_mora_pagada += cuota.monto_mora

                monto_restante -= total_cuota

        # Registrar pago
        payment = Payment(
            loan_id=loan_id,
            received_by=user_id,
            monto=monto,
            monto_mora=total_mora_pagada,
            metodo=metodo,
            referencia=referencia,
            gps_lat=gps_lat,
            gps_lng=gps_lng,
            gps_accuracy=gps_accuracy,
            gps_note=gps_note,
            source=source,
            notas=notas
        )
        db.add(payment)
        db.flush()

        # Guardar asignaciones por cuota
        from app.models.payment_allocation import PaymentAllocation
        for cuota in cuotas_pagadas_objs:
            total_cuota = cuota.monto + (cuota.monto_mora or 0)
            allocation = PaymentAllocation(
                payment_id=payment.id,
                schedule_id=cuota.id,
                amount_total=total_cuota,
                amount_mora=cuota.monto_mora or 0
            )
            db.add(allocation)

        # Actualizar préstamo
        loan.monto_pagado += monto
        loan.cuotas_pagadas += len(cuotas_pagadas)
        loan.mora_pagada += total_mora_pagada
        loan.fecha_ultimo_pago = date.today()

        # Actualizar estado
        LoanService.update_loan_status(db, loan)

        db.commit()

        return {
            "success": True,
            "monto_pagado": monto,
            "cuotas_pagadas": cuotas_pagadas,
            "mora_pagada": total_mora_pagada,
            "cambio": round(monto_restante, 2),
            "payment_id": payment.id
        }

    @staticmethod
    def update_loan_status(db: Session, loan: Loan):
        """Actualiza el estado del préstamo según pagos"""
        # Contar cuotas
        total_pendientes = db.query(PaymentSchedule).filter(
            PaymentSchedule.loan_id == loan.id,
            PaymentSchedule.pagado == False
        ).count()

        if total_pendientes == 0:
            loan.estado = 'pagado'
            # Actualizar cliente
            loan.client.prestamos_pagados += 1
            return

        # Contar cuotas vencidas
        today = date.today()
        vencidas = db.query(PaymentSchedule).filter(
            PaymentSchedule.loan_id == loan.id,
            PaymentSchedule.pagado == False,
            PaymentSchedule.fecha_vencimiento < today
        ).count()

        loan.cuotas_vencidas = vencidas

        if vencidas == 0:
            loan.estado = 'activo'
        elif vencidas <= 2:
            loan.estado = 'atrasado'
        else:
            loan.estado = 'vencido'

    @staticmethod
    def get_loans_for_collection(db: Session) -> List[Dict]:
        """Obtiene préstamos que requieren cobro"""
        today = date.today()

        loans = db.query(Loan).filter(
            Loan.estado.in_(['activo', 'atrasado', 'vencido', 'en_cobro'])
        ).all()

        result = []
        for loan in loans:
            vencidas = db.query(PaymentSchedule).filter(
                PaymentSchedule.loan_id == loan.id,
                PaymentSchedule.pagado == False,
                PaymentSchedule.fecha_vencimiento < today
            ).all()

            if vencidas:
                primera = min(vencidas, key=lambda x: x.fecha_vencimiento)
                dias_atraso = (today - primera.fecha_vencimiento).days

                result.append({
                    'loan_id': loan.id,
                    'client_id': loan.client_id,
                    'cliente_nombre': f"{loan.client.nombre} {loan.client.apellido}",
                    'telefono': loan.client.telefono,
                    'cuotas_vencidas': len(vencidas),
                    'dias_atraso': dias_atraso,
                    'monto_vencido': sum(c.monto for c in vencidas),
                    'estado': loan.estado
                })

        return sorted(result, key=lambda x: x['dias_atraso'], reverse=True)

    @staticmethod
    def get_loan_summary(db: Session, loan_id: int) -> Dict:
        """Obtiene resumen completo de un préstamo"""
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        if not loan:
            return None

        today = date.today()

        cuotas = db.query(PaymentSchedule).filter(
            PaymentSchedule.loan_id == loan_id
        ).order_by(PaymentSchedule.numero_cuota).all()

        cuotas_vencidas = [c for c in cuotas if not c.pagado and c.fecha_vencimiento < today]
        cuotas_pendientes = [c for c in cuotas if not c.pagado and c.fecha_vencimiento >= today]

        mora_total = sum(c.monto_mora or 0 for c in cuotas if not c.pagado)

        return {
            'loan': loan,
            'total_cuotas': len(cuotas),
            'cuotas_pagadas': len([c for c in cuotas if c.pagado]),
            'cuotas_vencidas': len(cuotas_vencidas),
            'cuotas_pendientes': len(cuotas_pendientes),
            'monto_vencido': sum(c.monto for c in cuotas_vencidas),
            'monto_pendiente': sum(c.monto for c in cuotas_pendientes),
            'mora_total': mora_total,
            'deuda_total': sum(c.monto for c in cuotas if not c.pagado) + mora_total,
            'schedule': cuotas
        }
