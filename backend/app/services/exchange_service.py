"""
Servicio de cambio de divisas USD/DOP
Obtiene tasas de múltiples fuentes y calcula márgenes de ganancia

Fuentes de datos:
1. Banco Central de la República Dominicana (BCRD) - Requiere token
2. APIs gratuitas internacionales (fallback)
"""
import httpx
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.exchange import ExchangeTransaction, ExchangeRate, ExchangeConfig


class ExchangeService:
    """Servicio para operaciones de cambio de divisas USD/DOP"""

    # API principal: exchangerate-api.com (gratuito, sin token)
    RATE_APIS = [
        # Fuente principal - ExchangeRate-API (gratuito, actualizado diariamente)
        {
            "name": "ExchangeRate-API",
            "url": "https://api.exchangerate-api.com/v4/latest/USD",
            "headers": lambda: None,
            "parser": lambda data: data.get("rates", {}).get("DOP"),
            "requires_token": False
        },
        # Fallback 1
        {
            "name": "frankfurter",
            "url": "https://api.frankfurter.app/latest?from=USD&to=DOP",
            "headers": lambda: None,
            "parser": lambda data: data.get("rates", {}).get("DOP"),
            "requires_token": False
        },
        # Fallback 2
        {
            "name": "fawazahmed0",
            "url": "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json",
            "headers": lambda: None,
            "parser": lambda data: data.get("usd", {}).get("dop"),
            "requires_token": False
        }
    ]

    # Cache de tasas (para no hacer muchas llamadas)
    _rate_cache: Dict = {}
    _cache_time: Optional[datetime] = None
    CACHE_DURATION = timedelta(minutes=15)

    @classmethod
    async def get_market_rate(cls) -> Optional[float]:
        """
        Obtiene la tasa de mercado USD/DOP desde ExchangeRate-API

        Fuente principal: api.exchangerate-api.com (gratuito, sin registro)
        Actualización: Diaria
        """

        # Verificar cache (15 minutos)
        if cls._cache_time and datetime.now() - cls._cache_time < cls.CACHE_DURATION:
            return cls._rate_cache.get("market_rate")

        # Intentar cada API en orden
        async with httpx.AsyncClient(timeout=10.0) as client:
            for api in cls.RATE_APIS:
                try:
                    response = await client.get(api["url"])

                    if response.status_code == 200:
                        data = response.json()
                        rate = api["parser"](data)
                        if rate:
                            cls._rate_cache["market_rate"] = float(rate)
                            cls._rate_cache["source"] = api["name"]
                            cls._cache_time = datetime.now()
                            print(f"Tasa USD/DOP obtenida de {api['name']}: {rate}")
                            return float(rate)
                except Exception as e:
                    print(f"Error fetching from {api['name']}: {e}")
                    continue

        # Si fallan todas las APIs, usar tasa por defecto
        return 60.50  # Tasa aproximada de respaldo

    @classmethod
    def get_config(cls, db: Session) -> ExchangeConfig:
        """Obtiene o crea la configuración de márgenes"""
        config = db.query(ExchangeConfig).first()
        if not config:
            config = ExchangeConfig(
                margen_compra=1.5,
                margen_venta=2.0
            )
            db.add(config)
            db.commit()
            db.refresh(config)
        return config

    @classmethod
    async def get_rates(cls, db: Session) -> Dict:
        """
        Obtiene las tasas de compra y venta con márgenes aplicados

        Returns:
            {
                "tasa_mercado": 58.50,
                "tasa_compra": 57.62,  # Compramos USD más barato
                "tasa_venta": 59.67,   # Vendemos USD más caro
                "margen_compra": 1.5,
                "margen_venta": 2.0,
                "spread": 2.05,
                "source": "exchangerate-api",
                "updated_at": "2024-01-15T10:30:00"
            }
        """
        config = cls.get_config(db)

        # Si hay tasas manuales configuradas
        if config.usar_tasas_manuales and config.tasa_compra_manual and config.tasa_venta_manual:
            market_rate = (config.tasa_compra_manual + config.tasa_venta_manual) / 2
            return {
                "tasa_mercado": market_rate,
                "tasa_compra": config.tasa_compra_manual,
                "tasa_venta": config.tasa_venta_manual,
                "margen_compra": config.margen_compra,
                "margen_venta": config.margen_venta,
                "spread": config.tasa_venta_manual - config.tasa_compra_manual,
                "source": "manual",
                "updated_at": datetime.now().isoformat()
            }

        # Obtener tasa del mercado
        market_rate = await cls.get_market_rate()

        # Calcular tasas con márgenes
        # Compra: compramos USD del cliente a menos del mercado
        tasa_compra = market_rate * (1 - config.margen_compra / 100)

        # Venta: vendemos USD al cliente a más del mercado
        tasa_venta = market_rate * (1 + config.margen_venta / 100)

        return {
            "tasa_mercado": round(market_rate, 2),
            "tasa_compra": round(tasa_compra, 2),
            "tasa_venta": round(tasa_venta, 2),
            "margen_compra": config.margen_compra,
            "margen_venta": config.margen_venta,
            "spread": round(tasa_venta - tasa_compra, 2),
            "source": cls._rate_cache.get("source", "default"),
            "updated_at": cls._cache_time.isoformat() if cls._cache_time else datetime.now().isoformat()
        }

    @classmethod
    async def calculate_exchange(
        cls,
        db: Session,
        tipo: str,  # "compra" o "venta"
        monto: float,
        moneda_origen: str = "DOP"  # DOP o USD
    ) -> Dict:
        """
        Calcula una operación de cambio

        tipo="compra": Nosotros compramos USD del cliente (cliente nos da USD)
        tipo="venta": Nosotros vendemos USD al cliente (cliente nos da DOP)

        Args:
            tipo: "compra" o "venta"
            monto: Cantidad
            moneda_origen: "DOP" o "USD" (qué moneda está dando el cliente)

        Returns:
            Desglose de la operación con ganancia
        """
        rates = await cls.get_rates(db)

        if tipo == "compra":
            # Cliente vende USD, nosotros compramos
            # Usamos tasa_compra (más baja)
            tasa = rates["tasa_compra"]

            if moneda_origen == "USD":
                monto_usd = monto
                monto_dop = monto * tasa
            else:
                monto_dop = monto
                monto_usd = monto / tasa

            # Ganancia: diferencia entre lo que vale en mercado y lo que pagamos
            valor_mercado = monto_usd * rates["tasa_mercado"]
            ganancia = valor_mercado - monto_dop

        else:  # venta
            # Cliente compra USD, nosotros vendemos
            # Usamos tasa_venta (más alta)
            tasa = rates["tasa_venta"]

            if moneda_origen == "DOP":
                monto_dop = monto
                monto_usd = monto / tasa
            else:
                monto_usd = monto
                monto_dop = monto * tasa

            # Ganancia: diferencia entre lo que cobramos y el valor de mercado
            valor_mercado = monto_usd * rates["tasa_mercado"]
            ganancia = monto_dop - valor_mercado

        return {
            "tipo": tipo,
            "monto_usd": round(monto_usd, 2),
            "monto_dop": round(monto_dop, 2),
            "tasa_mercado": rates["tasa_mercado"],
            "tasa_operacion": round(tasa, 2),
            "ganancia_dop": round(ganancia, 2),
            "ganancia_porcentaje": round((ganancia / monto_dop) * 100, 2) if monto_dop > 0 else 0
        }

    @classmethod
    def save_transaction(
        cls,
        db: Session,
        tipo: str,
        monto_usd: float,
        monto_dop: float,
        tasa_mercado: float,
        tasa_operacion: float,
        ganancia_dop: float,
        cliente_nombre: str = None,
        cliente_telefono: str = None,
        client_id: int = None,
        notas: str = None,
        user_id: int = None
    ) -> ExchangeTransaction:
        """Guarda una transacción de cambio"""

        transaction = ExchangeTransaction(
            tipo=tipo,
            client_id=client_id,
            cliente_nombre=cliente_nombre,
            cliente_telefono=cliente_telefono,
            monto_usd=monto_usd,
            monto_dop=monto_dop,
            tasa_mercado=tasa_mercado,
            tasa_operacion=tasa_operacion,
            ganancia_dop=ganancia_dop,
            notas=notas,
            created_by=user_id
        )

        db.add(transaction)
        db.commit()
        db.refresh(transaction)

        # Guardar la tasa en el historial
        rate_log = ExchangeRate(
            tasa_compra=tasa_operacion if tipo == "compra" else tasa_mercado * 0.985,
            tasa_venta=tasa_operacion if tipo == "venta" else tasa_mercado * 1.02,
            tasa_mercado=tasa_mercado,
            source="transaction"
        )
        db.add(rate_log)
        db.commit()

        return transaction

    @classmethod
    def get_today_summary(cls, db: Session) -> Dict:
        """Obtiene resumen de operaciones del día"""
        today = datetime.now().date()

        transactions = db.query(ExchangeTransaction).filter(
            func.date(ExchangeTransaction.created_at) == today
        ).all()

        total_compras = sum(t.monto_usd for t in transactions if t.tipo == "compra")
        total_ventas = sum(t.monto_usd for t in transactions if t.tipo == "venta")
        total_ganancia = sum(t.ganancia_dop for t in transactions)

        return {
            "fecha": today.isoformat(),
            "operaciones": len(transactions),
            "compras": {
                "cantidad": len([t for t in transactions if t.tipo == "compra"]),
                "total_usd": round(total_compras, 2),
            },
            "ventas": {
                "cantidad": len([t for t in transactions if t.tipo == "venta"]),
                "total_usd": round(total_ventas, 2),
            },
            "ganancia_total": round(total_ganancia, 2),
            "balance_usd": round(total_compras - total_ventas, 2)  # USD neto comprado
        }

    @classmethod
    def get_history(
        cls,
        db: Session,
        limit: int = 20,
        tipo: str = None
    ) -> list:
        """Obtiene historial de transacciones"""
        query = db.query(ExchangeTransaction).order_by(
            ExchangeTransaction.created_at.desc()
        )

        if tipo:
            query = query.filter(ExchangeTransaction.tipo == tipo)

        return query.limit(limit).all()

    @classmethod
    def get_weekly_stats(cls, db: Session) -> Dict:
        """Estadísticas de la última semana"""
        week_ago = datetime.now() - timedelta(days=7)

        transactions = db.query(ExchangeTransaction).filter(
            ExchangeTransaction.created_at >= week_ago
        ).all()

        # Agrupar por día
        daily_stats = {}
        for t in transactions:
            day = t.created_at.strftime("%Y-%m-%d")
            if day not in daily_stats:
                daily_stats[day] = {"ganancia": 0, "operaciones": 0, "volumen_usd": 0}
            daily_stats[day]["ganancia"] += t.ganancia_dop
            daily_stats[day]["operaciones"] += 1
            daily_stats[day]["volumen_usd"] += t.monto_usd

        return {
            "periodo": "7 días",
            "total_operaciones": len(transactions),
            "ganancia_total": round(sum(t.ganancia_dop for t in transactions), 2),
            "volumen_usd": round(sum(t.monto_usd for t in transactions), 2),
            "promedio_diario": round(sum(t.ganancia_dop for t in transactions) / 7, 2),
            "por_dia": [
                {"fecha": k, **v}
                for k, v in sorted(daily_stats.items())
            ]
        }

    @classmethod
    def update_config(
        cls,
        db: Session,
        margen_compra: float = None,
        margen_venta: float = None,
        tasa_compra_manual: float = None,
        tasa_venta_manual: float = None,
        usar_tasas_manuales: bool = None,
        user_id: int = None
    ) -> ExchangeConfig:
        """Actualiza la configuración de márgenes"""
        config = cls.get_config(db)

        if margen_compra is not None:
            config.margen_compra = margen_compra
        if margen_venta is not None:
            config.margen_venta = margen_venta
        if tasa_compra_manual is not None:
            config.tasa_compra_manual = tasa_compra_manual
        if tasa_venta_manual is not None:
            config.tasa_venta_manual = tasa_venta_manual
        if usar_tasas_manuales is not None:
            config.usar_tasas_manuales = 1 if usar_tasas_manuales else 0
        if user_id:
            config.updated_by = user_id

        db.commit()
        db.refresh(config)

        return config
