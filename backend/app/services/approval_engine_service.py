from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.credit_bureau import SharedCedulaRegistry
from app.models.loan import Loan, LoanConfig
from app.models.organization import Organization
from app.services.credit_bureau_service import CreditBureauService


class ApprovalEngineService:
    """
    Automated loan approval engine based on network credit data.
    Calculates approval decisions, amounts, and suggested terms.
    """

    # Risk tier configuration
    RISK_TIERS = {
        'excellent': {
            'min_score': 750,
            'max_amount': 50000,
            'rate_modifier': 0.9,
            'requires_references': 1
        },
        'good': {
            'min_score': 700,
            'max_amount': 35000,
            'rate_modifier': 1.0,
            'requires_references': 2
        },
        'fair': {
            'min_score': 650,
            'max_amount': 20000,
            'rate_modifier': 1.1,
            'requires_references': 2
        },
        'poor': {
            'min_score': 550,
            'max_amount': 10000,
            'rate_modifier': 1.3,
            'requires_references': 3
        },
        'very_poor': {
            'min_score': 0,
            'max_amount': 0,
            'rate_modifier': None,
            'requires_references': None
        }
    }

    @staticmethod
    def calculate_approval(
        db: Session,
        cedula: str,
        requested_amount: float,
        organization_id: int,
        income: Optional[float] = None,
        frecuencia: Optional[str] = None
    ) -> Dict:
        """
        Calculate loan approval decision based on network data.

        Returns comprehensive approval decision including:
        - Whether approved
        - Approved amount (may be less than requested)
        - Risk tier
        - Suggested loan terms
        - Conditions/requirements
        """
        # Get network profile
        profile = CreditBureauService.get_network_profile(
            db, cedula, organization_id, log_query=False
        )

        # Handle new clients (not in network)
        if not profile.get('in_network'):
            return ApprovalEngineService._approval_for_new_client(
                db, organization_id, requested_amount, income, frecuencia
            )

        # Get risk tier
        network_score = profile.get('network_score', 500)
        tier = ApprovalEngineService._get_risk_tier(network_score)
        tier_config = ApprovalEngineService.RISK_TIERS[tier]

        # Very poor tier - requires manual review
        if tier == 'very_poor':
            return {
                "approved": False,
                "requested_amount": requested_amount,
                "approved_amount": 0,
                "reason": "Score de red muy bajo. Requiere revision manual.",
                "risk_tier": tier,
                "network_score": network_score,
                "requires_manual_review": True,
                "suggested_terms": [],
                "conditions": []
            }

        # Calculate max amount based on tier
        max_amount = tier_config['max_amount']

        # Reduce based on active loans (30% per active loan, max 90%)
        active_loans = profile.get('active_loans', 0)
        loan_reduction = min(0.9, active_loans * 0.3)
        max_amount = int(max_amount * (1 - loan_reduction))

        # Reduce based on income if provided
        if income and income > 0:
            income_based_max = income * 0.4  # Max 40% of monthly income
            max_amount = min(max_amount, income_based_max)

        # Final approved amount
        approved_amount = min(requested_amount, max_amount)
        approved = approved_amount > 0

        # Generate conditions
        conditions = ApprovalEngineService._generate_conditions(
            tier, profile, approved_amount
        )

        # Generate suggested terms
        suggested_terms = ApprovalEngineService._generate_terms(
            db, organization_id, approved_amount, tier_config, frecuencia
        )

        # Build reason
        reason = ApprovalEngineService._build_approval_reason(
            approved, tier, network_score, active_loans, requested_amount, approved_amount
        )

        return {
            "approved": approved,
            "requested_amount": requested_amount,
            "approved_amount": approved_amount,
            "reason": reason,
            "risk_tier": tier,
            "network_score": network_score,
            "on_time_rate": profile.get('on_time_rate', 0),
            "active_loans_in_network": active_loans,
            "total_lenders": profile.get('total_lenders', 0),
            "requires_manual_review": False,
            "suggested_terms": suggested_terms,
            "conditions": conditions
        }

    @staticmethod
    def _approval_for_new_client(
        db: Session,
        organization_id: int,
        requested_amount: float,
        income: Optional[float],
        frecuencia: Optional[str]
    ) -> Dict:
        """Generate approval for a client not yet in the network"""
        # New clients get conservative limits
        tier = 'fair'
        tier_config = ApprovalEngineService.RISK_TIERS[tier]
        max_amount = 15000  # Conservative for new clients

        if income and income > 0:
            income_based_max = income * 0.3  # More conservative for new clients
            max_amount = min(max_amount, income_based_max)

        approved_amount = min(requested_amount, max_amount)

        suggested_terms = ApprovalEngineService._generate_terms(
            db, organization_id, approved_amount, tier_config, frecuencia
        )

        return {
            "approved": True,
            "requested_amount": requested_amount,
            "approved_amount": approved_amount,
            "reason": "Cliente nuevo en la red. Monto conservador aplicado.",
            "risk_tier": "new_client",
            "network_score": None,
            "on_time_rate": None,
            "active_loans_in_network": 0,
            "total_lenders": 0,
            "requires_manual_review": False,
            "suggested_terms": suggested_terms,
            "conditions": [
                "Requiere verificacion de cedula DGII",
                "Requiere minimo 2 referencias verificadas",
                "Primer pago en 15 dias"
            ]
        }

    @staticmethod
    def _get_risk_tier(score: int) -> str:
        """Determine risk tier from network score"""
        for tier_name, config in ApprovalEngineService.RISK_TIERS.items():
            if score >= config['min_score']:
                return tier_name
        return 'very_poor'

    @staticmethod
    def _generate_conditions(tier: str, profile: Dict, approved_amount: float) -> List[str]:
        """Generate approval conditions based on risk"""
        conditions = []
        tier_config = ApprovalEngineService.RISK_TIERS[tier]

        # Reference requirements
        refs_required = tier_config.get('requires_references', 2)
        conditions.append(f"Requiere {refs_required} referencias verificadas")

        # High risk conditions
        if tier in ['poor', 'fair']:
            conditions.append("Verificar direccion de domicilio")

        # Very high risk
        if tier == 'poor':
            conditions.append("Requiere foto de cedula (frente y reverso)")
            conditions.append("Primer pago en 7 dias")
        else:
            conditions.append("Primer pago en 15 dias")

        # Active loans warning
        if profile.get('active_loans', 0) >= 2:
            conditions.append("Advertencia: Cliente tiene multiples prestamos activos")

        # Large amount warning
        if approved_amount >= 30000:
            conditions.append("Monto alto: Requiere aprobacion de supervisor")

        return conditions

    @staticmethod
    def _generate_terms(
        db: Session,
        organization_id: int,
        amount: float,
        tier_config: Dict,
        preferred_frecuencia: Optional[str] = None
    ) -> List[Dict]:
        """Generate suggested loan terms based on amount and risk"""
        # Get organization's loan config
        org = db.query(Organization).filter(Organization.id == organization_id).first()

        # Get rates (with modifier)
        rate_modifier = tier_config.get('rate_modifier', 1.0)

        # Default rates if no org config
        base_rates = {
            'diaria': org.default_tasa_diaria if org else 3.0,
            'semanal': org.default_tasa_semanal if org else 5.0,
            'quincenal': org.default_tasa_quincenal if org else 8.0,
            'mensual': org.default_tasa_mensual if org else 10.0
        }

        # Default periods
        default_periods = {
            'diaria': 60,
            'semanal': 8,
            'quincenal': 6,
            'mensual': 12
        }

        terms = []

        # Frequencies to consider (prioritize preferred)
        frequencies = ['quincenal', 'semanal', 'diaria', 'mensual']
        if preferred_frecuencia and preferred_frecuencia in frequencies:
            frequencies.remove(preferred_frecuencia)
            frequencies.insert(0, preferred_frecuencia)

        for freq in frequencies[:3]:  # Top 3 options
            tasa = base_rates[freq] * rate_modifier
            periodos = default_periods[freq]

            # Calculate payment
            interes_total = amount * (tasa / 100)
            total_pagar = amount + interes_total
            cuota = total_pagar / periodos

            terms.append({
                "frecuencia": freq,
                "tasa": round(tasa, 2),
                "periodos": periodos,
                "cuota": round(cuota, 2),
                "interes_total": round(interes_total, 2),
                "total_pagar": round(total_pagar, 2)
            })

        return terms

    @staticmethod
    def _build_approval_reason(
        approved: bool,
        tier: str,
        score: int,
        active_loans: int,
        requested: float,
        approved_amount: float
    ) -> str:
        """Build human-readable approval reason"""
        if not approved:
            return "Solicitud no aprobada debido a alto riesgo crediticio."

        reasons = []

        # Tier description
        tier_names = {
            'excellent': 'Excelente historial crediticio',
            'good': 'Buen historial crediticio',
            'fair': 'Historial crediticio regular',
            'poor': 'Historial crediticio limitado'
        }
        reasons.append(tier_names.get(tier, 'Evaluacion completada'))

        # Score
        reasons.append(f"Score de red: {score}")

        # Amount adjustment
        if approved_amount < requested:
            reduction_pct = int((1 - approved_amount / requested) * 100)
            reasons.append(f"Monto reducido {reduction_pct}% por prestamos activos")

        if active_loans > 0:
            reasons.append(f"{active_loans} prestamo(s) activo(s) en la red")

        return ". ".join(reasons) + "."

    @staticmethod
    def pre_qualify(
        db: Session,
        cedula: str,
        organization_id: int
    ) -> Dict:
        """
        Quick pre-qualification check.
        Returns max amount client could be approved for without full application.
        """
        profile = CreditBureauService.get_network_profile(
            db, cedula, organization_id, log_query=False
        )

        if not profile.get('in_network'):
            return {
                "qualified": True,
                "max_amount": 15000,
                "message": "Cliente nuevo. Pre-calificado para hasta RD$15,000"
            }

        score = profile.get('network_score', 500)
        tier = ApprovalEngineService._get_risk_tier(score)

        if tier == 'very_poor':
            return {
                "qualified": False,
                "max_amount": 0,
                "message": "Cliente requiere revision manual antes de continuar"
            }

        tier_config = ApprovalEngineService.RISK_TIERS[tier]
        max_amount = tier_config['max_amount']

        # Reduce for active loans
        active_loans = profile.get('active_loans', 0)
        if active_loans > 0:
            max_amount = int(max_amount * (1 - min(0.9, active_loans * 0.3)))

        return {
            "qualified": True,
            "max_amount": max_amount,
            "risk_tier": tier,
            "network_score": score,
            "message": f"Pre-calificado para hasta RD${max_amount:,}"
        }
