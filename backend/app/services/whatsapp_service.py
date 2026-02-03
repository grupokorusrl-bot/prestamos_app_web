from datetime import datetime, date
from typing import Dict, List
from sqlalchemy.orm import Session
from app.models.whatsapp_log import WhatsAppLog
from app.models.conversation import Conversation, Message, HumanQueue
from app.models.client import Client

class WhatsAppService:
    """Servicio de WhatsApp (simulado, preparado para integración real)"""

    # Keywords para escalamiento
    HUMAN_KEYWORDS = ['representante', 'humano', 'persona', 'agente', 'ayuda']
    FRUSTRATION_KEYWORDS = ['molesto', 'enojado', 'furioso', 'absurdo', 'robo']

    @staticmethod
    def send_message(
        db: Session,
        phone: str,
        message: str,
        sender_type: str = "bot"
    ) -> Dict:
        """Envía mensaje de WhatsApp (simulado)"""
        # Guardar en log
        log = WhatsAppLog(
            phone=phone,
            message=message,
            sender_type=sender_type,
            direction="out",
            status="sent"
        )
        db.add(log)
        db.commit()

        # En producción, aquí se integraría con:
        # - Twilio WhatsApp API
        # - Meta Cloud API
        # - WhatsApp Business API

        return {
            "success": True,
            "phone": phone,
            "sender": sender_type,
            "timestamp": datetime.now().isoformat()
        }

    @staticmethod
    def get_or_create_conversation(db: Session, client_id: int) -> Conversation:
        """Obtiene conversación activa o crea una nueva"""
        conv = db.query(Conversation).filter(
            Conversation.client_id == client_id,
            Conversation.status != 'cerrada'
        ).first()

        if not conv:
            conv = Conversation(client_id=client_id, status='bot')
            db.add(conv)
            db.commit()
            db.refresh(conv)

        return conv

    @staticmethod
    def add_message(
        db: Session,
        conversation_id: int,
        direction: str,
        sender_type: str,
        content: str
    ) -> Message:
        """Agrega mensaje a una conversación"""
        msg = Message(
            conversation_id=conversation_id,
            direction=direction,
            sender_type=sender_type,
            content=content
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    def needs_human(message: str) -> tuple:
        """Verifica si el mensaje requiere atención humana"""
        message_lower = message.lower()

        for keyword in WhatsAppService.HUMAN_KEYWORDS:
            if keyword in message_lower:
                return (True, "Solicitud del cliente")

        for keyword in WhatsAppService.FRUSTRATION_KEYWORDS:
            if keyword in message_lower:
                return (True, "Cliente frustrado")

        return (False, None)

    @staticmethod
    def request_human(
        db: Session,
        client_id: int,
        reason: str,
        priority: int = 1
    ) -> HumanQueue:
        """Crea solicitud de atención humana"""
        conv = WhatsAppService.get_or_create_conversation(db, client_id)

        # Verificar si ya tiene ticket pendiente
        existing = db.query(HumanQueue).filter(
            HumanQueue.client_id == client_id,
            HumanQueue.status == 'pending'
        ).first()

        if existing:
            return existing

        ticket = HumanQueue(
            client_id=client_id,
            conversation_id=conv.id,
            reason=reason,
            priority=priority
        )
        db.add(ticket)

        conv.status = 'esperando_humano'

        db.commit()
        db.refresh(ticket)
        return ticket

    @staticmethod
    def get_pending_queue(db: Session) -> List[Dict]:
        """Obtiene cola de atención pendiente"""
        queue = db.query(HumanQueue).filter(
            HumanQueue.status == 'pending'
        ).order_by(
            HumanQueue.priority.desc(),
            HumanQueue.requested_at
        ).all()

        result = []
        for q in queue:
            client = db.query(Client).filter(Client.id == q.client_id).first()

            # Calcular minutos de espera
            wait_time = (datetime.now() - q.requested_at).total_seconds() / 60

            result.append({
                'ticket_id': q.id,
                'client_id': q.client_id,
                'cliente_nombre': f"{client.nombre} {client.apellido}" if client else "Desconocido",
                'telefono': client.telefono if client else "",
                'reason': q.reason,
                'priority': q.priority,
                'minutos_espera': round(wait_time, 1),
                'requested_at': q.requested_at.isoformat()
            })

        return result

    @staticmethod
    def take_case(
        db: Session,
        ticket_id: int,
        user_id: int,
        user_name: str
    ) -> bool:
        """Toma un caso de la cola"""
        ticket = db.query(HumanQueue).filter(
            HumanQueue.id == ticket_id,
            HumanQueue.status == 'pending'
        ).first()

        if not ticket:
            return False

        ticket.status = 'taken'
        ticket.taken_by = user_id
        ticket.taken_by_name = user_name
        ticket.taken_at = datetime.now()

        # Actualizar conversación
        conv = db.query(Conversation).filter(
            Conversation.id == ticket.conversation_id
        ).first()
        if conv:
            conv.status = 'con_humano'
            conv.handled_by = user_id
            conv.handler_name = user_name

        db.commit()
        return True

    @staticmethod
    def close_case(
        db: Session,
        ticket_id: int,
        resolution: str
    ) -> bool:
        """Cierra un caso"""
        ticket = db.query(HumanQueue).filter(
            HumanQueue.id == ticket_id
        ).first()

        if not ticket:
            return False

        ticket.status = 'closed'
        ticket.closed_at = datetime.now()
        ticket.resolution = resolution

        # Cerrar conversación
        conv = db.query(Conversation).filter(
            Conversation.id == ticket.conversation_id
        ).first()
        if conv:
            conv.status = 'cerrada'
            conv.ended_at = datetime.now()

        db.commit()
        return True

    @staticmethod
    def get_conversation_history(db: Session, client_id: int) -> List[Dict]:
        """Obtiene historial de mensajes"""
        conv = db.query(Conversation).filter(
            Conversation.client_id == client_id
        ).order_by(Conversation.started_at.desc()).first()

        if not conv:
            return []

        messages = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).order_by(Message.timestamp).all()

        return [{
            'id': m.id,
            'direction': m.direction,
            'sender_type': m.sender_type,
            'content': m.content,
            'timestamp': m.timestamp.isoformat()
        } for m in messages]

    @staticmethod
    def get_messages_today(db: Session) -> Dict:
        """Obtiene estadísticas de mensajes del día"""
        today = date.today()

        sent = db.query(WhatsAppLog).filter(
            WhatsAppLog.direction == 'out',
            WhatsAppLog.timestamp >= datetime.combine(today, datetime.min.time())
        ).count()

        received = db.query(WhatsAppLog).filter(
            WhatsAppLog.direction == 'in',
            WhatsAppLog.timestamp >= datetime.combine(today, datetime.min.time())
        ).count()

        return {
            'fecha': today.isoformat(),
            'enviados': sent,
            'recibidos': received
        }

    @staticmethod
    def get_queue_stats(db: Session) -> Dict:
        """Obtiene estadísticas de la cola"""
        pending = db.query(HumanQueue).filter(HumanQueue.status == 'pending').count()
        taken = db.query(HumanQueue).filter(HumanQueue.status == 'taken').count()

        today = date.today()
        closed_today = db.query(HumanQueue).filter(
            HumanQueue.status == 'closed',
            HumanQueue.closed_at >= datetime.combine(today, datetime.min.time())
        ).count()

        return {
            'pendientes': pending,
            'en_atencion': taken,
            'cerrados_hoy': closed_today
        }
