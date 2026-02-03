import os
import json
import httpx
from typing import Dict, Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from enum import Enum

from app.models.organization import Organization
from app.models.whatsapp_bot import WhatsAppBotSession, OCRResult, BotMessage
from app.models.client import Client
from app.models.loan import Loan
from app.services.credit_bureau_service import CreditBureauService
from app.services.approval_engine_service import ApprovalEngineService
from app.services.ocr_service import OCRService


class BotState(str, Enum):
    """WhatsApp bot conversation states"""
    IDLE = "idle"
    AWAITING_CEDULA = "awaiting_cedula"
    PROCESSING_IMAGE = "processing_image"
    SHOWING_PROFILE = "showing_profile"
    AWAITING_AMOUNT = "awaiting_amount"
    CONFIRMING_LOAN = "confirming_loan"
    COMPLETED = "completed"
    ERROR = "error"


class WhatsAppBotService:
    """
    WhatsApp bot service for loan applications via cedula photo.

    Flow:
    1. User sends message -> Bot asks for cedula photo
    2. User sends photo -> OCR extracts cedula
    3. Bot shows network profile and max approval
    4. User enters desired amount
    5. Bot shows terms and asks confirmation
    6. User confirms -> Loan created
    """

    META_API_VERSION = os.getenv("META_GRAPH_API_VERSION", "v18.0")
    META_API_BASE = f"https://graph.facebook.com/{META_API_VERSION}"

    def __init__(self, db: Session):
        self.db = db
        self.ocr_service = OCRService()

    async def handle_webhook(self, payload: Dict, organization_id: int) -> List[Dict]:
        """
        Handle incoming WhatsApp webhook payload.

        Args:
            payload: Webhook payload from Meta
            organization_id: ID of the organization receiving the message

        Returns:
            List of response messages to send
        """
        responses = []

        # Extract messages from webhook
        messages = self._extract_messages(payload)

        for msg in messages:
            phone = msg.get('from')
            msg_type = msg.get('type')

            # Get or create session
            session = self._get_or_create_session(phone, organization_id)

            # Log incoming message
            self._log_message(session.id, 'incoming', msg_type, msg)

            # Process based on message type and current state
            if msg_type == 'text':
                response = await self._handle_text_message(
                    session, msg.get('text', {}).get('body', '')
                )
            elif msg_type == 'image':
                response = await self._handle_image_message(
                    session, msg.get('image', {})
                )
            else:
                response = self._create_response(
                    "Lo siento, solo puedo procesar texto e imagenes. "
                    "Por favor envie una foto de su cedula."
                )

            # Log and store response
            if response:
                self._log_message(session.id, 'outgoing', 'text', response)
                responses.append({
                    'to': phone,
                    'message': response
                })

        return responses

    async def _handle_text_message(self, session: WhatsAppBotSession, text: str) -> Dict:
        """Handle incoming text message based on current state"""
        text = text.strip().upper()

        # Reset commands
        if text in ['REINICIAR', 'RESET', 'INICIO', 'HOLA', 'HI', 'HELLO']:
            return self._reset_session(session)

        # State-specific handling
        if session.state == BotState.IDLE:
            return self._handle_idle_state(session)

        elif session.state == BotState.AWAITING_CEDULA:
            # User sent text when we expected an image
            return self._create_response(
                "Por favor envie una *foto* de la cedula del cliente.\n\n"
                "Asegurese de que la imagen sea clara y se vean todos los numeros."
            )

        elif session.state == BotState.AWAITING_AMOUNT:
            return await self._handle_amount_input(session, text)

        elif session.state == BotState.CONFIRMING_LOAN:
            return await self._handle_confirmation(session, text)

        elif session.state == BotState.SHOWING_PROFILE:
            # Waiting for user to see profile
            return self._create_response(
                "Por favor revise el perfil del cliente arriba.\n\n"
                "Escriba el *monto* que desea solicitar (ej: 15000)"
            )

        else:
            return self._reset_session(session)

    async def _handle_image_message(self, session: WhatsAppBotSession, image_data: Dict) -> Dict:
        """Handle incoming image (cedula photo)"""
        # Update state
        session.state = BotState.PROCESSING_IMAGE
        self.db.commit()

        # Get image URL
        image_id = image_data.get('id')
        if not image_id:
            return self._create_response(
                "No pude procesar la imagen. Por favor intente de nuevo."
            )

        # Download and process image
        try:
            # Get organization for API credentials
            org = self.db.query(Organization).filter(
                Organization.id == session.organization_id
            ).first()

            if not org or not org.whatsapp_token:
                return self._create_response(
                    "Error de configuracion. Contacte al administrador."
                )

            # Get image URL from Meta API
            image_url = await self._get_media_url(image_id, org.whatsapp_token)

            if not image_url:
                return self._create_response(
                    "No pude descargar la imagen. Por favor intente de nuevo."
                )

            # Extract cedula via OCR
            ocr_result = await self.ocr_service.extract_cedula_from_url(image_url)

            # Save OCR result
            self._save_ocr_result(session, image_url, ocr_result)

            if not ocr_result.get('success'):
                session.state = BotState.AWAITING_CEDULA
                self.db.commit()
                return self._create_response(
                    "No pude identificar la cedula en la imagen.\n\n"
                    "Por favor envie una foto mas clara donde se vean los numeros."
                )

            cedula = ocr_result.get('cedula')
            session.extracted_cedula = cedula
            self.db.commit()

            # Get network profile
            return await self._show_network_profile(session, cedula)

        except Exception as e:
            session.state = BotState.AWAITING_CEDULA
            self.db.commit()
            return self._create_response(
                f"Error procesando la imagen: {str(e)}\n\n"
                "Por favor intente de nuevo."
            )

    async def _show_network_profile(self, session: WhatsAppBotSession, cedula: str) -> Dict:
        """Show network profile and approval info"""
        # Get network profile
        profile = CreditBureauService.get_network_profile(
            self.db, cedula, session.organization_id
        )

        # Get pre-qualification
        pre_qual = ApprovalEngineService.pre_qualify(
            self.db, cedula, session.organization_id
        )

        # Build response message
        if profile.get('in_network'):
            nombre = profile.get('nombre', 'No disponible')
            score = profile.get('network_score', 0)
            risk = profile.get('risk_level', 'medio')
            active = profile.get('active_loans', 0)
            on_time = profile.get('on_time_rate', 0)
            max_amount = pre_qual.get('max_amount', 0)

            # Risk emoji
            risk_emoji = {
                'bajo': '🟢',
                'medio': '🟡',
                'alto': '🔴'
            }.get(risk, '🟡')

            message = (
                f"*PERFIL DE CLIENTE*\n"
                f"━━━━━━━━━━━━━━━━━━━\n\n"
                f"📋 *Cedula:* {cedula}\n"
                f"👤 *Nombre:* {nombre}\n\n"
                f"*DATOS DE RED*\n"
                f"📊 Score: *{score}* {risk_emoji}\n"
                f"💳 Prestamos activos: *{active}*\n"
                f"✅ Pagos a tiempo: *{on_time:.1f}%*\n\n"
            )

            if pre_qual.get('qualified'):
                message += (
                    f"*APROBACION*\n"
                    f"💰 Monto maximo: *RD${max_amount:,.0f}*\n\n"
                    f"━━━━━━━━━━━━━━━━━━━\n"
                    f"Escriba el *monto* que desea solicitar:"
                )
                session.state = BotState.AWAITING_AMOUNT
            else:
                message += (
                    f"⚠️ *REQUIERE REVISION MANUAL*\n"
                    f"Este cliente necesita aprobacion del supervisor.\n\n"
                    f"Escriba *REINICIAR* para buscar otro cliente."
                )
                session.state = BotState.ERROR
        else:
            # New client
            max_amount = pre_qual.get('max_amount', 15000)
            message = (
                f"*CLIENTE NUEVO*\n"
                f"━━━━━━━━━━━━━━━━━━━\n\n"
                f"📋 *Cedula:* {cedula}\n"
                f"🆕 Primera vez en la red\n\n"
                f"*APROBACION*\n"
                f"💰 Monto maximo: *RD${max_amount:,.0f}*\n"
                f"(Monto conservador para nuevos clientes)\n\n"
                f"━━━━━━━━━━━━━━━━━━━\n"
                f"Escriba el *monto* que desea solicitar:"
            )
            session.state = BotState.AWAITING_AMOUNT

        # Store context
        session.context = {
            'profile': profile,
            'pre_qual': pre_qual
        }
        self.db.commit()

        return self._create_response(message)

    async def _handle_amount_input(self, session: WhatsAppBotSession, text: str) -> Dict:
        """Handle loan amount input"""
        # Extract number from text
        amount = self._extract_amount(text)

        if not amount or amount <= 0:
            return self._create_response(
                "Por favor escriba un monto valido.\n"
                "Ejemplo: *15000* o *RD$15,000*"
            )

        # Get approval
        cedula = session.extracted_cedula
        context = session.context or {}

        approval = ApprovalEngineService.calculate_approval(
            self.db,
            cedula,
            amount,
            session.organization_id
        )

        if not approval.get('approved'):
            message = (
                f"❌ *SOLICITUD NO APROBADA*\n\n"
                f"Monto solicitado: RD${amount:,.0f}\n"
                f"Razon: {approval.get('reason', 'No aprobado')}\n\n"
            )

            if approval.get('approved_amount', 0) > 0:
                message += (
                    f"💡 Puede solicitar hasta: RD${approval['approved_amount']:,.0f}\n\n"
                )

            message += "Escriba otro monto o *REINICIAR* para buscar otro cliente."
            return self._create_response(message)

        # Show terms and ask for confirmation
        approved_amount = approval.get('approved_amount', amount)
        terms = approval.get('suggested_terms', [])

        # Get best term (first one)
        if terms:
            term = terms[0]
            frecuencia = term.get('frecuencia', 'quincenal')
            cuota = term.get('cuota', 0)
            periodos = term.get('periodos', 6)
            tasa = term.get('tasa', 8)
            total = term.get('total_pagar', 0)

            freq_text = {
                'diaria': 'diarias',
                'semanal': 'semanales',
                'quincenal': 'quincenales',
                'mensual': 'mensuales'
            }.get(frecuencia, frecuencia)

            message = (
                f"✅ *PRESTAMO PRE-APROBADO*\n"
                f"━━━━━━━━━━━━━━━━━━━\n\n"
                f"💰 Monto: *RD${approved_amount:,.0f}*\n"
                f"📊 Tasa: *{tasa}%* {frecuencia}\n"
                f"📅 Cuotas: *{periodos}* {freq_text}\n"
                f"💵 Pago por cuota: *RD${cuota:,.0f}*\n"
                f"💳 Total a pagar: *RD${total:,.0f}*\n\n"
                f"━━━━━━━━━━━━━━━━━━━\n"
                f"Responda *SI* para crear el prestamo\n"
                f"Responda *NO* para cancelar"
            )

            # Store approval in context
            session.context = {
                **context,
                'approval': approval,
                'selected_term': term,
                'amount': approved_amount
            }
            session.state = BotState.CONFIRMING_LOAN
            self.db.commit()

            return self._create_response(message)
        else:
            return self._create_response(
                "Error calculando terminos. Intente de nuevo."
            )

    async def _handle_confirmation(self, session: WhatsAppBotSession, text: str) -> Dict:
        """Handle loan confirmation"""
        if text in ['SI', 'SÍ', 'YES', 'OK', 'CONFIRMAR']:
            # Create the loan
            return await self._create_loan(session)
        elif text in ['NO', 'CANCELAR', 'CANCEL']:
            session.state = BotState.AWAITING_AMOUNT
            self.db.commit()
            return self._create_response(
                "Prestamo cancelado.\n\n"
                "Escriba otro *monto* o *REINICIAR* para buscar otro cliente."
            )
        else:
            return self._create_response(
                "Por favor responda *SI* para confirmar o *NO* para cancelar."
            )

    async def _create_loan(self, session: WhatsAppBotSession) -> Dict:
        """Create the loan from bot session"""
        context = session.context or {}
        cedula = session.extracted_cedula
        approval = context.get('approval', {})
        term = context.get('selected_term', {})
        amount = context.get('amount', 0)

        try:
            # Find or create client
            client = self.db.query(Client).filter(
                Client.organization_id == session.organization_id,
                Client.cedula == cedula
            ).first()

            if not client:
                # Create new client
                profile = context.get('profile', {})
                client = Client(
                    organization_id=session.organization_id,
                    cedula=cedula,
                    nombre=profile.get('nombre', 'Por Verificar'),
                    apellido='',
                    telefono=session.phone_number,
                    direccion='Por Verificar',
                    cedula_verificada=profile.get('dgii_verified', False),
                    cedula_nombre_dgii=profile.get('nombre'),
                    cedula_estado=profile.get('estado_dgii'),
                    created_via='whatsapp_bot'
                )
                self.db.add(client)
                self.db.commit()
                self.db.refresh(client)

                # Link to credit bureau registry
                CreditBureauService.link_client_to_registry(self.db, client)

            # Create loan
            from datetime import date, timedelta

            frecuencia = term.get('frecuencia', 'quincenal')
            periodos = term.get('periodos', 6)
            tasa = term.get('tasa', 8)
            cuota = term.get('cuota', 0)
            interes_total = term.get('interes_total', 0)
            total_pagar = term.get('total_pagar', 0)

            # Calculate end date
            freq_days = {
                'diaria': 1,
                'semanal': 7,
                'quincenal': 15,
                'mensual': 30
            }
            days = freq_days.get(frecuencia, 15) * periodos

            loan = Loan(
                organization_id=session.organization_id,
                client_id=client.id,
                monto=amount,
                tasa_interes=tasa,
                frecuencia=frecuencia,
                periodos=periodos,
                cuota=cuota,
                interes_total=interes_total,
                total_pagar=total_pagar,
                fecha_inicio=date.today(),
                fecha_fin=date.today() + timedelta(days=days),
                estado='aprobado',
                created_via='whatsapp_bot',
                bot_session_id=session.id,
                auto_approved=True,
                approval_score=approval.get('network_score'),
                approval_risk_level=approval.get('risk_tier')
            )
            self.db.add(loan)
            self.db.commit()
            self.db.refresh(loan)

            # Update session
            session.loan_created = True
            session.loan_id = loan.id
            session.state = BotState.COMPLETED
            session.completed_at = datetime.utcnow()
            self.db.commit()

            # Record to network
            CreditBureauService.record_loan_to_network(self.db, loan)

            message = (
                f"🎉 *PRESTAMO CREADO*\n"
                f"━━━━━━━━━━━━━━━━━━━\n\n"
                f"📋 Prestamo #: *{loan.id}*\n"
                f"👤 Cliente: {client.nombre}\n"
                f"💰 Monto: RD${amount:,.0f}\n"
                f"📅 {periodos} cuotas de RD${cuota:,.0f}\n\n"
                f"El prestamo ha sido registrado exitosamente.\n\n"
                f"Escriba *REINICIAR* para procesar otro cliente."
            )

            return self._create_response(message)

        except Exception as e:
            session.state = BotState.ERROR
            self.db.commit()
            return self._create_response(
                f"Error creando el prestamo: {str(e)}\n\n"
                f"Contacte al administrador."
            )

    def _handle_idle_state(self, session: WhatsAppBotSession) -> Dict:
        """Handle initial contact"""
        org = self.db.query(Organization).filter(
            Organization.id == session.organization_id
        ).first()
        org_name = org.name if org else "Prestamos"

        session.state = BotState.AWAITING_CEDULA
        self.db.commit()

        return self._create_response(
            f"👋 *Bienvenido a {org_name}*\n\n"
            f"Soy su asistente virtual para prestamos.\n\n"
            f"📸 Por favor envie una *foto de la cedula* del cliente "
            f"para consultar su perfil crediticio y calcular su aprobacion.\n\n"
            f"_Asegurese de que la imagen sea clara y se vean todos los numeros._"
        )

    def _reset_session(self, session: WhatsAppBotSession) -> Dict:
        """Reset session to initial state"""
        session.state = BotState.IDLE
        session.extracted_cedula = None
        session.context = {}
        session.loan_created = False
        session.loan_id = None
        self.db.commit()

        return self._handle_idle_state(session)

    def _get_or_create_session(self, phone: str, organization_id: int) -> WhatsAppBotSession:
        """Get existing session or create new one"""
        session = self.db.query(WhatsAppBotSession).filter(
            WhatsAppBotSession.organization_id == organization_id,
            WhatsAppBotSession.phone_number == phone,
            WhatsAppBotSession.state != BotState.COMPLETED
        ).first()

        if not session:
            session = WhatsAppBotSession(
                organization_id=organization_id,
                phone_number=phone,
                state=BotState.IDLE
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)

        return session

    def _extract_messages(self, payload: Dict) -> List[Dict]:
        """Extract messages from webhook payload"""
        messages = []

        try:
            entry = payload.get('entry', [])
            for e in entry:
                changes = e.get('changes', [])
                for change in changes:
                    value = change.get('value', {})
                    msgs = value.get('messages', [])
                    messages.extend(msgs)
        except Exception:
            pass

        return messages

    async def _get_media_url(self, media_id: str, token: str) -> Optional[str]:
        """Get downloadable URL for media from Meta API"""
        try:
            async with httpx.AsyncClient() as client:
                # First get media info
                response = await client.get(
                    f"{self.META_API_BASE}/{media_id}",
                    headers={"Authorization": f"Bearer {token}"}
                )
                response.raise_for_status()
                data = response.json()
                return data.get('url')
        except Exception:
            return None

    def _save_ocr_result(
        self,
        session: WhatsAppBotSession,
        image_url: str,
        result: Dict
    ):
        """Save OCR processing result"""
        ocr_result = OCRResult(
            session_id=session.id,
            organization_id=session.organization_id,
            image_url=image_url,
            extracted_cedula=result.get('cedula'),
            extracted_name=result.get('name'),
            confidence_score=result.get('confidence', 0),
            raw_text=result.get('raw_text'),
            ocr_provider=result.get('provider'),
            success=result.get('success', False),
            error_message=result.get('error')
        )
        self.db.add(ocr_result)
        self.db.commit()

    def _log_message(
        self,
        session_id: int,
        direction: str,
        msg_type: str,
        content: Dict
    ):
        """Log bot message"""
        try:
            message = BotMessage(
                session_id=session_id,
                direction=direction,
                message_type=msg_type,
                content=json.dumps(content) if isinstance(content, dict) else str(content)
            )
            self.db.add(message)
            self.db.commit()
        except Exception:
            pass  # Don't fail on logging errors

    def _create_response(self, text: str) -> Dict:
        """Create response message dict"""
        return {
            "type": "text",
            "text": {"body": text}
        }

    def _extract_amount(self, text: str) -> Optional[float]:
        """Extract numeric amount from text"""
        # Remove common formatting
        text = text.replace('RD$', '').replace('RD', '')
        text = text.replace(',', '').replace('.', '')
        text = text.strip()

        # Try to find a number
        import re
        match = re.search(r'(\d+)', text)
        if match:
            return float(match.group(1))
        return None

    async def send_message(
        self,
        phone: str,
        message: Dict,
        organization_id: int
    ) -> bool:
        """Send WhatsApp message via Meta API"""
        org = self.db.query(Organization).filter(
            Organization.id == organization_id
        ).first()

        if not org or not org.whatsapp_phone_id or not org.whatsapp_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.META_API_BASE}/{org.whatsapp_phone_id}/messages",
                    headers={
                        "Authorization": f"Bearer {org.whatsapp_token}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "messaging_product": "whatsapp",
                        "to": phone,
                        "type": message.get("type", "text"),
                        **message
                    }
                )
                return response.status_code == 200
        except Exception:
            return False
