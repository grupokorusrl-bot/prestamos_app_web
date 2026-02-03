from typing import Dict, Optional, List
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.credit_bureau import SharedCedulaRegistry, NetworkCreditHistory, CreditBureauQuery
from app.models.client import Client
from app.models.loan import Loan
from app.models.payment import PaymentSchedule
from app.models.organization import Organization


class CreditBureauService:
    """
    Manages shared credit bureau data across all organizations.
    Provides anonymized credit information while protecting lender identity.
    """

    # Score weights
    PAYMENT_HISTORY_WEIGHT = 0.40
    DEBT_LOAD_WEIGHT = 0.25
    HISTORY_LENGTH_WEIGHT = 0.15
    ACTIVE_LOANS_WEIGHT = 0.10
    COMPLETION_RATE_WEIGHT = 0.10

    BASE_SCORE = 500

    @staticmethod
    def register_cedula(db: Session, cedula: str, dgii_data: Optional[dict] = None) -> SharedCedulaRegistry:
        """
        Register or update a cedula in the shared registry.
        Called when any organization adds a client with this cedula.
        """
        # Check if cedula already exists
        registry = db.query(SharedCedulaRegistry).filter(
            SharedCedulaRegistry.cedula == cedula
        ).first()

        if registry:
            # Update DGII data if provided and not already verified
            if dgii_data and not registry.dgii_verified:
                registry.nombre_dgii = dgii_data.get('nombre')
                registry.estado_dgii = dgii_data.get('estado')
                registry.dgii_verified = True
                registry.dgii_verified_at = datetime.utcnow()
            registry.updated_at = datetime.utcnow()
        else:
            # Create new registry entry
            registry = SharedCedulaRegistry(
                cedula=cedula,
                nombre_dgii=dgii_data.get('nombre') if dgii_data else None,
                estado_dgii=dgii_data.get('estado') if dgii_data else None,
                dgii_verified=bool(dgii_data),
                dgii_verified_at=datetime.utcnow() if dgii_data else None,
                network_score=CreditBureauService.BASE_SCORE,
                network_risk_level="medio",
                total_organizations=0
            )
            db.add(registry)

        db.commit()
        db.refresh(registry)
        return registry

    @staticmethod
    def get_network_profile(
        db: Session,
        cedula: str,
        requesting_org_id: int,
        log_query: bool = True
    ) -> Dict:
        """
        Get anonymized credit profile for a cedula.
        Returns network-wide data without exposing specific lender identities.
        """
        # Find in registry
        registry = db.query(SharedCedulaRegistry).filter(
            SharedCedulaRegistry.cedula == cedula
        ).first()

        if not registry:
            # Not in network - return basic response
            return {
                "cedula": cedula,
                "in_network": False,
                "network_score": None,
                "risk_level": None,
                "message": "Cedula no encontrada en la red. Cliente nuevo."
            }

        # Get credit history
        history = db.query(NetworkCreditHistory).filter(
            NetworkCreditHistory.registry_id == registry.id
        ).all()

        # Build history summary (anonymized)
        history_summary = []
        for h in history:
            history_summary.append({
                "amount_range": h.loan_amount_range,
                "status": h.loan_status,
                "behavior": h.payment_behavior,
                "on_time_rate": h.on_time_rate,
                "frequency": h.frecuencia
            })

        # Calculate recommendation
        recommendation = CreditBureauService._get_approval_recommendation(
            registry.network_score,
            registry.total_active_loans,
            registry.on_time_payment_rate
        )

        # Log the query
        if log_query:
            query_log = CreditBureauQuery(
                organization_id=requesting_org_id,
                user_id=None,  # Will be set by the API
                cedula=cedula,
                registry_id=registry.id,
                query_type="lookup",
                source="web",
                found_in_network=True,
                network_score_at_query=registry.network_score,
                risk_level_at_query=registry.network_risk_level
            )
            db.add(query_log)
            db.commit()

        return {
            "cedula": cedula,
            "nombre": registry.nombre_dgii,
            "dgii_verified": registry.dgii_verified,
            "estado_dgii": registry.estado_dgii,
            "in_network": True,
            "network_score": registry.network_score,
            "risk_level": registry.network_risk_level,
            "total_lenders": registry.total_organizations,
            "active_loans": registry.total_active_loans,
            "completed_loans": registry.total_completed_loans,
            "defaulted_loans": registry.total_defaulted_loans,
            "on_time_rate": registry.on_time_payment_rate,
            "first_seen": registry.first_seen.isoformat() if registry.first_seen else None,
            "last_activity": registry.last_activity.isoformat() if registry.last_activity else None,
            "history_summary": history_summary,
            "recommendation": recommendation
        }

    @staticmethod
    def record_loan_to_network(db: Session, loan: Loan) -> NetworkCreditHistory:
        """
        Add or update loan data in network history.
        Called when a loan is created or updated.
        """
        # Get client's registry entry
        client = db.query(Client).filter(Client.id == loan.client_id).first()
        if not client or not client.registry_id:
            return None

        registry = db.query(SharedCedulaRegistry).filter(
            SharedCedulaRegistry.id == client.registry_id
        ).first()
        if not registry:
            return None

        # Check if this loan already has a network history entry
        history = db.query(NetworkCreditHistory).filter(
            NetworkCreditHistory.loan_id == loan.id
        ).first()

        # Calculate payment behavior
        on_time_rate = 0
        if loan.cuotas_pagadas > 0:
            # Get payment schedule data
            schedules = db.query(PaymentSchedule).filter(
                PaymentSchedule.loan_id == loan.id,
                PaymentSchedule.pagado == True
            ).all()

            on_time = sum(1 for s in schedules if s.dias_atraso <= 0)
            on_time_rate = (on_time / len(schedules) * 100) if schedules else 0

        behavior = NetworkCreditHistory.calculate_behavior(on_time_rate)

        # Get amount range
        amount_range = registry.get_amount_range(loan.monto)

        # Determine loan status for network
        if loan.estado == "pagado":
            network_status = "completed"
        elif loan.estado in ["vencido", "en_cobro"]:
            network_status = "defaulted"
        else:
            network_status = "active"

        if history:
            # Update existing entry
            history.loan_status = network_status
            history.payment_behavior = behavior
            history.total_payments = loan.cuotas_pagadas
            history.on_time_payments = int(on_time_rate * loan.cuotas_pagadas / 100) if loan.cuotas_pagadas > 0 else 0
            history.late_payments = loan.cuotas_pagadas - history.on_time_payments
            history.on_time_rate = on_time_rate
            history.max_days_late = loan.dias_mora
            history.current_days_late = loan.dias_mora if network_status == "active" else 0
            history.last_payment_month = datetime.utcnow().strftime("%Y-%m") if loan.fecha_ultimo_pago else None
            if network_status != "active":
                history.end_month = datetime.utcnow().strftime("%Y-%m")
        else:
            # Create new entry
            history = NetworkCreditHistory(
                registry_id=registry.id,
                organization_id=loan.organization_id,
                loan_id=loan.id,
                loan_amount_range=amount_range,
                loan_status=network_status,
                payment_behavior=behavior,
                frecuencia=loan.frecuencia,
                total_payments=loan.cuotas_pagadas,
                on_time_payments=0,
                late_payments=0,
                on_time_rate=on_time_rate,
                max_days_late=loan.dias_mora,
                start_month=loan.fecha_inicio.strftime("%Y-%m") if loan.fecha_inicio else datetime.utcnow().strftime("%Y-%m")
            )
            db.add(history)

        db.commit()

        # Update registry aggregates
        CreditBureauService.update_registry_stats(db, registry.id)

        return history

    @staticmethod
    def update_registry_stats(db: Session, registry_id: int) -> None:
        """
        Recalculate all aggregate statistics for a registry entry.
        Called after loan or payment updates.
        """
        registry = db.query(SharedCedulaRegistry).filter(
            SharedCedulaRegistry.id == registry_id
        ).first()
        if not registry:
            return

        # Get all history entries for this registry
        history_entries = db.query(NetworkCreditHistory).filter(
            NetworkCreditHistory.registry_id == registry_id
        ).all()

        # Calculate aggregates
        org_ids = set()
        active_loans = 0
        completed_loans = 0
        defaulted_loans = 0
        total_on_time = 0
        total_payments = 0

        for h in history_entries:
            org_ids.add(h.organization_id)
            total_on_time += h.on_time_payments
            total_payments += h.total_payments

            if h.loan_status == "active":
                active_loans += 1
            elif h.loan_status == "completed":
                completed_loans += 1
            elif h.loan_status == "defaulted":
                defaulted_loans += 1

        # Update registry
        registry.total_organizations = len(org_ids)
        registry.total_active_loans = active_loans
        registry.total_completed_loans = completed_loans
        registry.total_defaulted_loans = defaulted_loans
        registry.total_payments_made = total_payments
        registry.total_payments_on_time = total_on_time
        registry.on_time_payment_rate = (total_on_time / total_payments * 100) if total_payments > 0 else 0
        registry.last_activity = datetime.utcnow()

        # Recalculate network score
        registry.network_score = CreditBureauService.calculate_network_score(db, registry_id)
        registry.network_risk_level = CreditBureauService._get_risk_level(registry.network_score)
        registry.score_last_calculated = datetime.utcnow()

        db.commit()

    @staticmethod
    def calculate_network_score(db: Session, registry_id: int) -> int:
        """
        Calculate network-wide score from all lender data.
        Returns score between 300-850.
        """
        registry = db.query(SharedCedulaRegistry).filter(
            SharedCedulaRegistry.id == registry_id
        ).first()
        if not registry:
            return CreditBureauService.BASE_SCORE

        score = CreditBureauService.BASE_SCORE
        history = db.query(NetworkCreditHistory).filter(
            NetworkCreditHistory.registry_id == registry_id
        ).all()

        if not history:
            return score

        # Factor 1: Payment History (40%)
        # Based on on-time payment rate
        on_time_rate = registry.on_time_payment_rate
        if on_time_rate >= 95:
            payment_factor = 100
        elif on_time_rate >= 85:
            payment_factor = 50
        elif on_time_rate >= 70:
            payment_factor = 0
        elif on_time_rate >= 50:
            payment_factor = -50
        else:
            payment_factor = -100

        score += int(payment_factor * CreditBureauService.PAYMENT_HISTORY_WEIGHT)

        # Factor 2: Debt Load (25%)
        # Active loans vs completed
        total_loans = len(history)
        active_loans = registry.total_active_loans
        if total_loans > 0:
            active_ratio = active_loans / total_loans
            if active_ratio <= 0.3:
                debt_factor = 75
            elif active_ratio <= 0.5:
                debt_factor = 25
            elif active_ratio <= 0.7:
                debt_factor = -25
            else:
                debt_factor = -75
        else:
            debt_factor = 0

        score += int(debt_factor * CreditBureauService.DEBT_LOAD_WEIGHT)

        # Factor 3: History Length (15%)
        # Time since first seen
        if registry.first_seen:
            days_in_network = (datetime.utcnow() - registry.first_seen).days
            if days_in_network > 365:
                length_factor = 75
            elif days_in_network > 180:
                length_factor = 50
            elif days_in_network > 90:
                length_factor = 25
            else:
                length_factor = 0
        else:
            length_factor = 0

        score += int(length_factor * CreditBureauService.HISTORY_LENGTH_WEIGHT)

        # Factor 4: Number of Active Loans (10%)
        if active_loans == 0:
            active_factor = 50
        elif active_loans == 1:
            active_factor = 25
        elif active_loans == 2:
            active_factor = 0
        elif active_loans <= 4:
            active_factor = -50
        else:
            active_factor = -100

        score += int(active_factor * CreditBureauService.ACTIVE_LOANS_WEIGHT)

        # Factor 5: Completion Rate (10%)
        if registry.total_completed_loans > 0:
            if registry.total_defaulted_loans == 0:
                completion_factor = 75
            else:
                default_ratio = registry.total_defaulted_loans / (registry.total_completed_loans + registry.total_defaulted_loans)
                if default_ratio <= 0.1:
                    completion_factor = 50
                elif default_ratio <= 0.25:
                    completion_factor = 0
                else:
                    completion_factor = -75
        else:
            completion_factor = 0

        score += int(completion_factor * CreditBureauService.COMPLETION_RATE_WEIGHT)

        # Ensure score is within bounds
        return max(300, min(850, score))

    @staticmethod
    def _get_risk_level(score: int) -> str:
        """Determine risk level from score"""
        if score >= 700:
            return "bajo"
        elif score >= 550:
            return "medio"
        else:
            return "alto"

    @staticmethod
    def _get_approval_recommendation(
        score: int,
        active_loans: int,
        on_time_rate: float
    ) -> Dict:
        """Generate loan approval recommendation based on network data"""
        # Base max amount from score
        if score >= 750:
            base_max = 50000
            tier = "excellent"
        elif score >= 700:
            base_max = 35000
            tier = "good"
        elif score >= 650:
            base_max = 20000
            tier = "fair"
        elif score >= 550:
            base_max = 10000
            tier = "poor"
        else:
            return {
                "approved": False,
                "max_amount": 0,
                "tier": "very_poor",
                "risk_assessment": "Alto riesgo. Requiere revision manual.",
                "suggested_terms": []
            }

        # Reduce max based on active loans
        reduction = min(0.9, active_loans * 0.3)  # Max 90% reduction
        adjusted_max = int(base_max * (1 - reduction))

        # Generate suggested terms
        suggested_terms = [
            {
                "frecuencia": "quincenal",
                "suggested_amount": min(adjusted_max, 15000),
                "typical_periodos": 6
            },
            {
                "frecuencia": "semanal",
                "suggested_amount": min(adjusted_max, 10000),
                "typical_periodos": 8
            }
        ]

        return {
            "approved": True,
            "max_amount": adjusted_max,
            "tier": tier,
            "risk_assessment": f"Score {score}. {'Buen' if on_time_rate >= 80 else 'Revisar'} historial de pagos.",
            "suggested_terms": suggested_terms
        }

    @staticmethod
    def link_client_to_registry(db: Session, client: Client) -> SharedCedulaRegistry:
        """
        Link a client to the shared registry.
        Creates registry entry if doesn't exist.
        """
        # Check if already linked
        if client.registry_id:
            return db.query(SharedCedulaRegistry).filter(
                SharedCedulaRegistry.id == client.registry_id
            ).first()

        # Find or create registry entry
        registry = CreditBureauService.register_cedula(
            db,
            client.cedula,
            {
                "nombre": client.cedula_nombre_dgii or f"{client.nombre} {client.apellido}",
                "estado": client.cedula_estado or "ACTIVO"
            } if client.cedula_verificada else None
        )

        # Link client to registry
        client.registry_id = registry.id
        db.commit()

        return registry
