from typing import Dict
from sqlalchemy.orm import Session
from app.models.client import Client
from app.models.loan import Loan

class ScoringService:
    """
    Servicio de scoring interno.
    Score range: 300-850 (similar a FICO)

    Factores:
    - Historial de pagos (35%)
    - Préstamos actuales (30%)
    - Antigüedad (15%)
    - Moras históricas (20%)
    """

    # Score base
    BASE_SCORE = 500

    # Rangos
    RANGES = {
        'excelente': (750, 850),
        'bueno': (700, 749),
        'regular': (650, 699),
        'bajo': (550, 649),
        'muy_bajo': (300, 549)
    }

    # Niveles de riesgo
    RISK_LEVELS = {
        'bajo': (700, 850),
        'medio': (550, 699),
        'alto': (300, 549)
    }

    @staticmethod
    def calculate_score(db: Session, client_id: int) -> Dict:
        """Calcula el score de un cliente"""
        client = db.query(Client).filter(Client.id == client_id).first()
        if not client:
            return {"error": "Cliente no encontrado"}

        score = ScoringService.BASE_SCORE
        factors = []

        # Factor 1: Historial de pagos (35% del score)
        # +50 puntos por cada préstamo pagado a tiempo
        # -30 puntos por cada préstamo con mora
        if client.total_prestamos > 0:
            ratio_pagados = client.prestamos_pagados / client.total_prestamos
            payment_factor = int((ratio_pagados * 150) - 75)  # -75 a +75
            score += payment_factor
            factors.append({
                'factor': 'Historial de pagos',
                'peso': '35%',
                'valor': f"{client.prestamos_pagados}/{client.total_prestamos} pagados",
                'impacto': payment_factor
            })
        else:
            factors.append({
                'factor': 'Historial de pagos',
                'peso': '35%',
                'valor': 'Sin historial',
                'impacto': 0
            })

        # Factor 2: Préstamos actuales (30%)
        loans_activos = db.query(Loan).filter(
            Loan.client_id == client_id,
            Loan.estado.in_(['activo', 'atrasado'])
        ).count()

        loans_vencidos = db.query(Loan).filter(
            Loan.client_id == client_id,
            Loan.estado.in_(['vencido', 'en_cobro'])
        ).count()

        current_factor = 0
        if loans_vencidos > 0:
            current_factor = -100
        elif loans_activos == 0:
            current_factor = 25
        elif loans_activos <= 2:
            current_factor = 0
        else:
            current_factor = -50

        score += current_factor
        factors.append({
            'factor': 'Préstamos actuales',
            'peso': '30%',
            'valor': f"{loans_activos} activos, {loans_vencidos} vencidos",
            'impacto': current_factor
        })

        # Factor 3: Antigüedad (15%)
        from datetime import date
        if client.fecha_registro:
            dias_cliente = (date.today() - client.fecha_registro.date()).days
            if dias_cliente > 365:
                antiguedad_factor = 50
            elif dias_cliente > 180:
                antiguedad_factor = 25
            elif dias_cliente > 90:
                antiguedad_factor = 10
            else:
                antiguedad_factor = 0
        else:
            antiguedad_factor = 0
            dias_cliente = 0

        score += antiguedad_factor
        factors.append({
            'factor': 'Antigüedad',
            'peso': '15%',
            'valor': f"{dias_cliente} días",
            'impacto': antiguedad_factor
        })

        # Factor 4: Moras históricas (20%)
        mora_factor = 0
        if client.dias_mora_acumulados == 0:
            mora_factor = 50
        elif client.dias_mora_acumulados <= 10:
            mora_factor = 0
        elif client.dias_mora_acumulados <= 30:
            mora_factor = -50
        else:
            mora_factor = -100

        score += mora_factor
        factors.append({
            'factor': 'Moras históricas',
            'peso': '20%',
            'valor': f"{client.dias_mora_acumulados} días acumulados",
            'impacto': mora_factor
        })

        # Ajustar a rango válido
        score = max(300, min(850, score))

        # Determinar nivel y riesgo
        nivel = 'muy_bajo'
        for name, (min_score, max_score) in ScoringService.RANGES.items():
            if min_score <= score <= max_score:
                nivel = name
                break

        riesgo = 'alto'
        for name, (min_score, max_score) in ScoringService.RISK_LEVELS.items():
            if min_score <= score <= max_score:
                riesgo = name
                break

        return {
            'score': score,
            'nivel': nivel,
            'riesgo': riesgo,
            'factors': factors,
            'recomendacion': ScoringService.get_recommendation(score, riesgo)
        }

    @staticmethod
    def get_recommendation(score: int, riesgo: str) -> Dict:
        """Genera recomendación basada en el score"""
        if riesgo == 'bajo':
            return {
                'aprobacion': 'recomendado',
                'monto_maximo': 50000,
                'mensaje': 'Cliente con excelente historial. Aprobar sin restricciones.'
            }
        elif riesgo == 'medio':
            return {
                'aprobacion': 'con_condiciones',
                'monto_maximo': 25000,
                'mensaje': 'Aprobar con monto limitado. Verificar referencias.'
            }
        else:
            return {
                'aprobacion': 'no_recomendado',
                'monto_maximo': 10000,
                'mensaje': 'Alto riesgo. Requiere aprobación especial y garantías adicionales.'
            }

    @staticmethod
    def update_client_score(db: Session, client_id: int) -> int:
        """Actualiza el score del cliente en la base de datos"""
        result = ScoringService.calculate_score(db, client_id)

        if 'error' in result:
            return None

        client = db.query(Client).filter(Client.id == client_id).first()
        if client:
            client.score_interno = result['score']
            client.nivel_riesgo = result['riesgo']
            db.commit()

        return result['score']

    @staticmethod
    def get_score_distribution(db: Session) -> Dict:
        """Obtiene distribución de scores de todos los clientes"""
        clients = db.query(Client).filter(Client.activo == True).all()

        distribution = {
            'excelente': 0,
            'bueno': 0,
            'regular': 0,
            'bajo': 0,
            'muy_bajo': 0
        }

        for client in clients:
            score = client.score_interno or ScoringService.BASE_SCORE
            for nivel, (min_s, max_s) in ScoringService.RANGES.items():
                if min_s <= score <= max_s:
                    distribution[nivel] += 1
                    break

        return {
            'total_clientes': len(clients),
            'distribucion': distribution,
            'promedio': sum(c.score_interno or 500 for c in clients) / len(clients) if clients else 0
        }
