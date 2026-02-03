from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional
import os

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Sistema de Préstamos"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite:///./prestamos.db"

    # JWT
    SECRET_KEY: str = "tu-super-secreto-cambiar-en-produccion-123456789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 horas

    # Préstamos - Configuración fija
    LOAN_DAILY_RATE: float = Field(0.03, alias="TASA_DIARIA")  # 3% diario
    LOAN_DAILY_PERIODS: int = 60   # 60 días
    LOAN_WEEKLY_RATE: float = Field(0.05, alias="TASA_SEMANAL") # 5% semanal
    LOAN_WEEKLY_PERIODS: int = 8   # 8 semanas

    # Mora
    MORA_RATE: float = 0.10        # 10%
    MORA_GRACE_DAYS: int = Field(2, alias="GRACE_DAYS")       # 2 días de gracia

    # Crypto margen
    CRYPTO_MARGIN: float = 0.05   # 5%
    USD_DOP_RATE: float = 58.50

    EXCHANGE_MARGEN_COMPRA: float = 1.5
    EXCHANGE_MARGEN_VENTA: float = 2.0

    # Receipts
    RECEIPT_HASH_SECRET: str = "receipt-hash-secret-change"
    RECEIPT_VERIFY_BASE_URL: str = "https://example.com/receipts/verify"

    # Public app base URL (for loan request links)
    PUBLIC_APP_BASE_URL: str = "http://localhost:5173"

    # Cash variance thresholds
    CASH_VARIANCE_AMOUNT_THRESHOLD: float = 500.0
    CASH_VARIANCE_PERCENT_THRESHOLD: float = 2.0

    # DGII Scraping
    DGII_URL: str = "https://dgii.gov.do/app/WebApps/ConsultasWeb2/ConsultasWeb/consultas/ciudadanos.aspx"

settings = Settings()
