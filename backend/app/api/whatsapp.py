from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.whatsapp_service import WhatsAppService
from app.services.mora_service import MoraService
from app.models.client import Client
from app.models.loan import Loan

router = APIRouter()


class SendMessageRequest(BaseModel):
    phone: str
    message: str
    sender_type: str = "bot"


class TakeCaseRequest(BaseModel):
    ticket_id: int


class CloseCaseRequest(BaseModel):
    ticket_id: int
    resolution: str


class ReplyRequest(BaseModel):
    ticket_id: int
    message: str


@router.post("/send")
def send_message(
    data: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Envía un mensaje de WhatsApp (simulado)"""
    result = WhatsAppService.send_message(
        db=db,
        phone=data.phone,
        message=data.message,
        sender_type=data.sender_type
    )
    return result


@router.get("/queue")
def get_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene la cola de atención pendiente"""
    queue = WhatsAppService.get_pending_queue(db)

    # Agregar información de mora para cada cliente
    for item in queue:
        # Buscar préstamos vencidos del cliente
        loans = db.query(Loan).filter(
            Loan.client_id == item['client_id'],
            Loan.estado.in_(['vencido', 'en_cobro', 'atrasado'])
        ).all()

        mora_total = 0
        for loan in loans:
            mora_info = MoraService.calculate_mora(db, loan.id)
            mora_total += mora_info['mora_total']

        item['mora_total'] = mora_total

    return queue


@router.get("/queue/stats")
def get_queue_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene estadísticas de la cola"""
    return WhatsAppService.get_queue_stats(db)


@router.post("/queue/take")
def take_case(
    data: TakeCaseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Toma un caso de la cola"""
    success = WhatsAppService.take_case(
        db=db,
        ticket_id=data.ticket_id,
        user_id=current_user.id,
        user_name=current_user.full_name or current_user.username
    )

    if not success:
        raise HTTPException(status_code=400, detail="No se pudo tomar el caso")

    return {"message": "Caso tomado exitosamente"}


@router.post("/queue/close")
def close_case(
    data: CloseCaseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Cierra un caso"""
    success = WhatsAppService.close_case(
        db=db,
        ticket_id=data.ticket_id,
        resolution=data.resolution
    )

    if not success:
        raise HTTPException(status_code=400, detail="No se pudo cerrar el caso")

    return {"message": "Caso cerrado exitosamente"}


@router.post("/reply")
def reply_to_client(
    data: ReplyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Responde a un cliente como representante"""
    from app.models.conversation import HumanQueue, Conversation, Message

    # Obtener ticket
    ticket = db.query(HumanQueue).filter(HumanQueue.id == data.ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")

    if ticket.status != 'taken':
        raise HTTPException(status_code=400, detail="Debe tomar el caso primero")

    # Obtener cliente
    client = db.query(Client).filter(Client.id == ticket.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    # Agregar mensaje a la conversación
    WhatsAppService.add_message(
        db=db,
        conversation_id=ticket.conversation_id,
        direction='out',
        sender_type='human',
        content=data.message
    )

    # Enviar WhatsApp
    WhatsAppService.send_message(
        db=db,
        phone=client.telefono,
        message=data.message,
        sender_type='human'
    )

    return {"message": "Respuesta enviada"}


@router.get("/conversation/{client_id}")
def get_conversation(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene el historial de conversación de un cliente"""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    history = WhatsAppService.get_conversation_history(db, client_id)

    # Obtener información de mora
    loans = db.query(Loan).filter(
        Loan.client_id == client_id,
        Loan.estado.in_(['vencido', 'en_cobro', 'atrasado'])
    ).all()

    mora_info = None
    for loan in loans:
        mora_info = MoraService.calculate_mora(db, loan.id)
        break

    return {
        'client': {
            'id': client.id,
            'nombre': f"{client.nombre} {client.apellido}",
            'telefono': client.telefono,
            'cedula': client.cedula
        },
        'mora_info': mora_info,
        'messages': history
    }


@router.get("/messages/today")
def get_messages_today(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene estadísticas de mensajes del día"""
    return WhatsAppService.get_messages_today(db)
