from datetime import datetime, date
from typing import Dict, List, Optional, Tuple
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.lottery import LotteryTicket, LotteryResult, LotteryDrawSchedule
from app.models.client import Client
from app.models.loan import Loan
from app.services.batch_service import BatchService
from app.services.whatsapp_service import WhatsAppService
from app.services.sms_service import SmsService


class LotteryService:
    """Servicio de loteria - logica de apuestas, pagos y controles antifraude."""

    ODDS = {
        "quiniela_1": 80,
        "quiniela_2": 20,
        "quiniela_3": 7,
        "pale_1_2": 1500,
        "pale_1_3": 1500,
        "pale_2_3": 1500,
        "tripleta": 10000,  # Ajustar segun banca
    }
    ALLOWED_BET_TYPES = set(ODDS.keys())

    @staticmethod
    def _normalize_number(value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if value.isdigit() is False:
            return None
        if len(value) > 2:
            return None
        return value.zfill(2)

    @staticmethod
    def parse_numbers(raw: str) -> List[str]:
        if not raw:
            raise ValueError("Numeros requeridos")
        normalized = raw.replace(",", "-").replace(" ", "-")
        parts = [p for p in normalized.split("-") if p]
        numbers: List[str] = []
        for part in parts:
            num = LotteryService._normalize_number(part)
            if not num:
                raise ValueError("Numero invalido, use 00-99")
            numbers.append(num)
        return numbers

    @staticmethod
    def validar_apuesta(bet_type: str, numbers: List[str]) -> None:
        if bet_type not in LotteryService.ALLOWED_BET_TYPES:
            raise ValueError("Tipo de apuesta invalido")

        if bet_type.startswith("quiniela"):
            if len(numbers) != 1:
                raise ValueError("Quiniela requiere 1 numero")
        elif bet_type.startswith("pale"):
            if len(numbers) != 2:
                raise ValueError("Pale requiere 2 numeros")
        elif bet_type == "tripleta":
            if len(numbers) != 3:
                raise ValueError("Tripleta requiere 3 numeros")

    @staticmethod
    def calcular_pago_esperado(bet_type: str, amount: float) -> float:
        if bet_type not in LotteryService.ODDS:
            raise ValueError("Tipo de apuesta sin odds configurado")
        return round(amount * LotteryService.ODDS[bet_type], 2)

    @staticmethod
    def evaluar_resultado(
        bet_type: str,
        numbers: List[str],
        result: LotteryResult,
        amount: float
    ) -> Tuple[float, bool]:
        if not result:
            return 0.0, False

        first = LotteryService._normalize_number(result.first_prize)
        second = LotteryService._normalize_number(result.second_prize)
        third = LotteryService._normalize_number(result.third_prize)

        if not all([first, second, third]):
            return 0.0, False

        if bet_type.startswith("quiniela"):
            prize_map = {"1": first, "2": second, "3": third}
            target = bet_type.split("_")[-1]
            if numbers[0] == prize_map.get(target):
                return LotteryService.calcular_pago_esperado(bet_type, amount), True
            return 0.0, False

        if bet_type.startswith("pale"):
            pair = bet_type.split("_")[-2:]
            prize_map = {"1": first, "2": second, "3": third}
            target_nums = [prize_map.get(pair[0]), prize_map.get(pair[1])]
            if set(numbers) == set(target_nums):
                return LotteryService.calcular_pago_esperado(bet_type, amount), True
            return 0.0, False

        if bet_type == "tripleta":
            if set(numbers) == set([first, second, third]):
                return LotteryService.calcular_pago_esperado(bet_type, amount), True
            return 0.0, False

        return 0.0, False

    @staticmethod
    def puede_jugar_credito(db: Session, client_id: int) -> bool:
        loan = db.query(Loan).filter(
            Loan.client_id == client_id,
            Loan.estado.in_(["activo", "atrasado", "vencido", "en_cobro"])
        ).order_by(Loan.dias_mora.desc()).first()

        if not loan:
            return False

        if loan.dias_mora and loan.dias_mora > 3:
            return False

        return True

    @staticmethod
    def aplicar_control_caja(
        db: Session,
        rutero_id: int,
        amount: float,
        batch_date: date
    ) -> int:
        batch = BatchService.get_or_create_batch(db, rutero_id, batch_date)

        if batch.cash_limit and batch.cash_limit > 0:
            if (batch.cash_used + amount) > batch.cash_limit:
                raise ValueError("Limite diario de caja excedido")

        batch.cash_used += amount
        db.commit()
        return batch.id

    @staticmethod
    def generar_ticket_number() -> str:
        return f"LT-{datetime.utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    @staticmethod
    def build_receipt_message(ticket: LotteryTicket, client: Client) -> str:
        return (
            "Ticket de Loteria\n"
            f"Cliente: {client.nombre} {client.apellido}\n"
            f"Ticket: {ticket.ticket_number}\n"
            f"Loteria: {ticket.lottery_name}\n"
            f"Apuesta: {ticket.bet_type} {ticket.numbers}\n"
            f"Monto: RD${ticket.amount:,.2f}\n"
            f"Sorteo: {ticket.draw_date} {ticket.draw_time or ''}\n"
            "Guarde este recibo."
        )

    @staticmethod
    def enviar_ticket(db: Session, ticket: LotteryTicket, client: Client) -> Tuple[str, str, Optional[str]]:
        message = LotteryService.build_receipt_message(ticket, client)

        wa_result = WhatsAppService.send_message(
            db=db,
            phone=client.telefono,
            message=message,
            sender_type="bot"
        )

        if wa_result.get("success"):
            return "whatsapp", "sent", None

        sms_success = SmsService.send_sms(client.telefono, message)
        if sms_success:
            return "sms", "unconfirmed", None

        return "sms", "failed", "WhatsApp y SMS fallaron"

    @staticmethod
    def generar_escpos(ticket: LotteryTicket, client: Client) -> str:
        lines = [
            "\x1b@",  # init
            "\x1b!\x38",  # double size
            "BANCA\n",
            "\x1b!\x00",
            f"Ticket: {ticket.ticket_number}\n",
            f"Cliente: {client.nombre} {client.apellido}\n",
            f"Loteria: {ticket.lottery_name}\n",
            f"Apuesta: {ticket.bet_type} {ticket.numbers}\n",
            f"Monto: RD${ticket.amount:,.2f}\n",
            f"Sorteo: {ticket.draw_date} {ticket.draw_time or ''}\n",
            "\n",
            "Gracias\n",
            "\n\n",
            "\x1dV\x00"  # cut
        ]
        return "".join(lines)
