from fastapi import APIRouter
from .auth import router as auth_router
from .clients import router as clients_router
from .loans import router as loans_router
from .payments import router as payments_router
from .cedula import router as cedula_router
from .crypto import router as crypto_router
from .whatsapp import router as whatsapp_router
from .reports import router as reports_router
from .exchange import router as exchange_router
from .credit_bureau import router as credit_bureau_router
from .whatsapp_bot import router as whatsapp_bot_router
from .organizations import router as organizations_router
from .receipts import router as receipts_router
from .batches import router as batches_router
from .routes import router as routes_router
from .disputes import router as disputes_router
from .expenses import router as expenses_router
from .invoices import router as invoices_router
from .lottery import router as lottery_router
from .loan_requests import router as loan_requests_router, public_router as public_loan_router
from .reconciliation import router as reconciliation_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["Autenticación"])
api_router.include_router(clients_router, prefix="/clients", tags=["Clientes"])
api_router.include_router(loans_router, prefix="/loans", tags=["Préstamos"])
api_router.include_router(payments_router, prefix="/payments", tags=["Pagos"])
api_router.include_router(cedula_router, prefix="/cedula", tags=["Cédula"])
api_router.include_router(crypto_router, prefix="/crypto", tags=["Crypto"])
api_router.include_router(exchange_router, prefix="/exchange", tags=["Cambio de Divisas"])
api_router.include_router(whatsapp_router, prefix="/whatsapp", tags=["WhatsApp"])
api_router.include_router(reports_router, prefix="/reports", tags=["Reportes"])
api_router.include_router(credit_bureau_router, prefix="/credit-bureau", tags=["Credit Bureau"])
api_router.include_router(whatsapp_bot_router, prefix="/whatsapp-bot", tags=["WhatsApp Bot"])
api_router.include_router(organizations_router, prefix="/organizations", tags=["Organizaciones"])
api_router.include_router(receipts_router, prefix="/receipts", tags=["Recibos"])
api_router.include_router(batches_router, prefix="/batches", tags=["Batches"])
api_router.include_router(routes_router, prefix="/routes", tags=["Rutas"])
api_router.include_router(disputes_router, prefix="/disputes", tags=["Disputas"])
api_router.include_router(expenses_router, prefix="/expenses", tags=["Gastos"])
api_router.include_router(invoices_router, prefix="/invoices", tags=["Facturación"])
api_router.include_router(lottery_router, prefix="/lottery-sales", tags=["Lotería"])
api_router.include_router(loan_requests_router, prefix="/loan-requests", tags=["Solicitudes"])
api_router.include_router(reconciliation_router, prefix="/reconciliation", tags=["Conciliación"])
api_router.include_router(public_loan_router, prefix="/public", tags=["Solicitudes Públicas"])
