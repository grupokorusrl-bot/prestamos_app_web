"""
Servicio de cotización crypto usando múltiples APIs:
- Binance (principal) - Precios en tiempo real
- CoinGecko (respaldo) - Precios con cambio 24h
SOLO INFORMATIVO - No realiza transacciones reales.
"""
import httpx
import asyncio
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.crypto import CryptoQuote
from app.core.config import settings


class CryptoService:
    """
    Servicio de cotización crypto con precios reales.
    Usa Binance como fuente principal (actualización en tiempo real).
    SOLO INFORMATIVO - No realiza transacciones reales.
    """

    # Mapeo de símbolos a pares de Binance
    BINANCE_PAIRS = {
        'BTC': 'BTCUSDT',
        'ETH': 'ETHUSDT',
        'SOL': 'SOLUSDT',
        'BNB': 'BNBUSDT',
        'XRP': 'XRPUSDT',
        'ADA': 'ADAUSDT',
        'DOGE': 'DOGEUSDT',
        'DOT': 'DOTUSDT',
        'AVAX': 'AVAXUSDT',
        'MATIC': 'MATICUSDT',
        'LINK': 'LINKUSDT',
        'LTC': 'LTCUSDT'
    }

    # Stablecoins (precio fijo)
    STABLECOINS = {
        'USDT': 1.00,
        'USDC': 1.00,
        'BUSD': 1.00,
        'DAI': 1.00
    }

    # Mapeo para CoinGecko (respaldo)
    COINGECKO_IDS = {
        'BTC': 'bitcoin',
        'ETH': 'ethereum',
        'SOL': 'solana',
        'BNB': 'binancecoin',
        'XRP': 'ripple',
        'ADA': 'cardano',
        'DOGE': 'dogecoin',
        'DOT': 'polkadot',
        'AVAX': 'avalanche-2',
        'MATIC': 'matic-network',
        'LINK': 'chainlink',
        'LTC': 'litecoin'
    }

    # Cache de precios
    _price_cache: Dict = {}
    _cache_time: Optional[datetime] = None
    CACHE_DURATION = timedelta(seconds=30)  # Actualizar cada 30 segundos

    DEFAULT_MARGIN = settings.CRYPTO_MARGIN  # 3%

    @classmethod
    async def fetch_prices_from_binance(cls) -> Dict:
        """Obtiene precios en tiempo real de Binance API (público, sin API key)"""
        prices = {}
        changes = {}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Obtener precios actuales
                symbols = list(cls.BINANCE_PAIRS.values())
                symbols_param = str(symbols).replace("'", '"')

                # Endpoint para múltiples precios
                price_response = await client.get(
                    "https://api.binance.com/api/v3/ticker/price",
                )

                # Endpoint para cambios 24h
                ticker_response = await client.get(
                    "https://api.binance.com/api/v3/ticker/24hr",
                )

                if price_response.status_code == 200:
                    price_data = price_response.json()
                    price_map = {item['symbol']: float(item['price']) for item in price_data}

                    for symbol, pair in cls.BINANCE_PAIRS.items():
                        if pair in price_map:
                            prices[symbol] = price_map[pair]

                if ticker_response.status_code == 200:
                    ticker_data = ticker_response.json()
                    change_map = {item['symbol']: float(item['priceChangePercent']) for item in ticker_data}

                    for symbol, pair in cls.BINANCE_PAIRS.items():
                        if pair in change_map:
                            changes[symbol] = change_map[pair]

                # Agregar stablecoins
                for stable, price in cls.STABLECOINS.items():
                    prices[stable] = price
                    changes[stable] = 0.0

                if prices:
                    cls._price_cache = {
                        'prices': prices,
                        'changes': changes,
                        'source': 'Binance'
                    }
                    cls._cache_time = datetime.now()
                    print(f"✓ Precios actualizados de Binance: BTC=${prices.get('BTC', 0):,.2f}")
                    return prices

        except Exception as e:
            print(f"⚠ Error Binance API: {e}")

        return {}

    @classmethod
    async def fetch_prices_from_coingecko(cls) -> Dict:
        """Obtiene precios de CoinGecko API (respaldo)"""
        try:
            ids = ','.join(cls.COINGECKO_IDS.values())

            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    "https://api.coingecko.com/api/v3/simple/price",
                    params={
                        "ids": ids,
                        "vs_currencies": "usd",
                        "include_24hr_change": "true"
                    }
                )

                if response.status_code == 200:
                    data = response.json()
                    prices = {}
                    changes = {}

                    for symbol, gecko_id in cls.COINGECKO_IDS.items():
                        if gecko_id in data:
                            prices[symbol] = data[gecko_id].get('usd', 0)
                            changes[symbol] = data[gecko_id].get('usd_24h_change', 0)

                    # Agregar stablecoins
                    for stable, price in cls.STABLECOINS.items():
                        prices[stable] = price
                        changes[stable] = 0.0

                    if prices:
                        cls._price_cache = {
                            'prices': prices,
                            'changes': changes,
                            'source': 'CoinGecko'
                        }
                        cls._cache_time = datetime.now()
                        print(f"✓ Precios de CoinGecko: BTC=${prices.get('BTC', 0):,.2f}")
                        return prices

        except Exception as e:
            print(f"⚠ Error CoinGecko API: {e}")

        return {}

    @classmethod
    async def get_prices(cls, force_refresh: bool = False) -> Dict:
        """
        Obtiene precios actuales de crypto.
        Primero intenta Binance (tiempo real), luego CoinGecko.
        """
        # Verificar cache (si no es forzado)
        if not force_refresh and cls._cache_time:
            if datetime.now() - cls._cache_time < cls.CACHE_DURATION:
                return {
                    'prices': cls._price_cache.get('prices', {}),
                    'changes': cls._price_cache.get('changes', {}),
                    'usd_dop_rate': await cls._get_usd_dop_rate(),
                    'source': cls._price_cache.get('source', 'cache'),
                    'updated_at': cls._cache_time.isoformat(),
                    'cached': True
                }

        # Intentar Binance primero (más confiable y en tiempo real)
        prices = await cls.fetch_prices_from_binance()

        # Si Binance falla, intentar CoinGecko
        if not prices:
            print("⚠ Binance falló, intentando CoinGecko...")
            prices = await cls.fetch_prices_from_coingecko()

        # Si ambos fallan, usar precios de emergencia
        if not prices:
            print("⚠ Usando precios de emergencia")
            prices = {
                'BTC': 97000.00,
                'ETH': 3200.00,
                'SOL': 200.00,
                'BNB': 650.00,
                'XRP': 2.30,
                'ADA': 0.90,
                'DOGE': 0.32,
                'DOT': 6.50,
                'USDT': 1.00,
                'USDC': 1.00
            }
            cls._price_cache = {'prices': prices, 'changes': {}, 'source': 'Fallback'}
            cls._cache_time = datetime.now()

        return {
            'prices': prices,
            'changes': cls._price_cache.get('changes', {}),
            'usd_dop_rate': await cls._get_usd_dop_rate(),
            'source': cls._price_cache.get('source', 'Unknown'),
            'updated_at': datetime.now().isoformat(),
            'cached': False
        }

    @classmethod
    async def _get_usd_dop_rate(cls) -> float:
        """Obtiene tasa USD/DOP del servicio de exchange"""
        try:
            from app.services.exchange_service import ExchangeService
            rate = await ExchangeService.get_market_rate()
            return rate or 60.50
        except:
            return 60.50

    @classmethod
    async def calculate_quote(
        cls,
        monto_dop: float,
        crypto: str,
        margin: float = None
    ) -> Dict:
        """
        Calcula cotización de crypto con precios reales.
        SOLO INFORMATIVO - No realiza transacciones.
        """
        crypto = crypto.upper()

        all_cryptos = list(cls.BINANCE_PAIRS.keys()) + list(cls.STABLECOINS.keys())
        if crypto not in all_cryptos:
            return {"error": f"Crypto '{crypto}' no disponible. Disponibles: {', '.join(all_cryptos)}"}

        if monto_dop <= 0:
            return {"error": "El monto debe ser mayor a 0"}

        if margin is None:
            margin = cls.DEFAULT_MARGIN

        # Obtener precios reales (forzar actualización para cotizaciones)
        price_data = await cls.get_prices(force_refresh=True)
        prices = price_data['prices']
        usd_dop_rate = price_data['usd_dop_rate']
        source = price_data['source']

        precio_crypto = prices.get(crypto, 0)

        if precio_crypto <= 0:
            return {"error": f"No se pudo obtener precio de {crypto}"}

        # Convertir DOP a USD
        monto_usd = monto_dop / usd_dop_rate

        # Aplicar margen
        monto_usd_neto = monto_usd * (1 - margin)

        # Calcular cantidad de crypto
        cantidad_crypto = monto_usd_neto / precio_crypto

        # Ganancia del negocio
        ganancia_dop = monto_dop * margin

        # Cambio 24h
        change_24h = price_data['changes'].get(crypto, 0)

        return {
            'monto_dop': round(monto_dop, 2),
            'tasa_usd_dop': usd_dop_rate,
            'monto_usd': round(monto_usd, 2),
            'crypto': crypto,
            'precio_crypto': round(precio_crypto, 2),
            'change_24h': round(change_24h, 2),
            'margin': margin,
            'margin_percent': f"{int(margin * 100)}%",
            'cantidad_crypto': round(cantidad_crypto, 8),
            'ganancia_dop': round(ganancia_dop, 2),
            'monto_usd_neto': round(monto_usd_neto, 2),
            'source': source,
            'timestamp': datetime.now().isoformat()
        }

    @staticmethod
    def save_quote(
        db: Session,
        quote: Dict,
        client_id: int = None,
        user_id: int = None
    ) -> CryptoQuote:
        """Guarda cotización en la base de datos"""
        crypto_quote = CryptoQuote(
            client_id=client_id,
            created_by=user_id,
            monto_dop=quote['monto_dop'],
            tasa_usd_dop=quote['tasa_usd_dop'],
            monto_usd=quote['monto_usd'],
            crypto=quote['crypto'],
            precio_crypto=quote['precio_crypto'],
            cantidad_crypto=quote['cantidad_crypto'],
            margen=quote['margin'],
            ganancia_dop=quote['ganancia_dop']
        )
        db.add(crypto_quote)
        db.commit()
        db.refresh(crypto_quote)
        return crypto_quote

    @staticmethod
    def get_quote_history(
        db: Session,
        client_id: int = None,
        limit: int = 20
    ) -> List[Dict]:
        """Obtiene historial de cotizaciones"""
        query = db.query(CryptoQuote)

        if client_id:
            query = query.filter(CryptoQuote.client_id == client_id)

        quotes = query.order_by(CryptoQuote.fecha.desc()).limit(limit).all()

        return [{
            'id': q.id,
            'client_id': q.client_id,
            'monto_dop': q.monto_dop,
            'crypto': q.crypto,
            'cantidad_crypto': q.cantidad_crypto,
            'precio_crypto': q.precio_crypto,
            'ganancia_dop': q.ganancia_dop,
            'estado': q.estado,
            'fecha': q.fecha.isoformat() if q.fecha else None
        } for q in quotes]

    @staticmethod
    def get_daily_summary(db: Session) -> Dict:
        """Obtiene resumen del día"""
        today = date.today()

        quotes = db.query(CryptoQuote).filter(
            CryptoQuote.fecha >= datetime.combine(today, datetime.min.time())
        ).all()

        return {
            'fecha': today.isoformat(),
            'cotizaciones': len(quotes),
            'volumen_dop': sum(q.monto_dop for q in quotes),
            'ganancia_total': sum(q.ganancia_dop for q in quotes)
        }

    @staticmethod
    def confirm_quote(db: Session, quote_id: int) -> bool:
        """Marca una cotización como confirmada"""
        quote = db.query(CryptoQuote).filter(CryptoQuote.id == quote_id).first()
        if quote:
            quote.estado = 'confirmado'
            db.commit()
            return True
        return False
