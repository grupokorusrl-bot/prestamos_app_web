import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Bitcoin, DollarSign, TrendingUp, TrendingDown, Calculator, Save, RefreshCw } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import Badge from '@/components/ui/Badge'
import { cryptoApi } from '@/lib/api'
import { formatCurrency, formatNumber } from '@/lib/utils'

const CRYPTO_ICONS = {
  BTC: '₿',
  ETH: 'Ξ',
  SOL: '◎',
  BNB: '🔶',
  XRP: '✕',
  ADA: '₳',
  DOGE: '🐕',
  DOT: '●',
  AVAX: '🔺',
  MATIC: '⬡',
  LINK: '⬡',
  LTC: 'Ł',
  USDT: '₮',
  USDC: '$'
}

export default function Crypto() {
  const [prices, setPrices] = useState(null)
  const [quote, setQuote] = useState(null)
  const [history, setHistory] = useState([])
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [form, setForm] = useState({ monto_dop: '', crypto: 'BTC' })

  useEffect(() => {
    fetchData()
    // Auto-refresh prices every 30 seconds
    const interval = setInterval(fetchPrices, 30000)
    return () => clearInterval(interval)
  }, [])

  const fetchData = async () => {
    try {
      const [pricesRes, historyRes, summaryRes] = await Promise.all([
        cryptoApi.getPrices(),
        cryptoApi.getHistory({ limit: 10 }),
        cryptoApi.getSummary()
      ])
      setPrices(pricesRes.data)
      setHistory(historyRes.data)
      setSummary(summaryRes.data)
    } catch (e) {
      console.error('Error fetching crypto data:', e)
    }
  }

  const fetchPrices = async () => {
    try {
      const { data } = await cryptoApi.getPrices()
      setPrices(data)
    } catch (e) {}
  }

  const refreshPrices = async () => {
    setRefreshing(true)
    try {
      const { data } = await cryptoApi.getPrices()
      setPrices(data)
    } catch (e) {
      console.error('Error refreshing prices:', e)
    } finally {
      setRefreshing(false)
    }
  }

  const calculateQuote = async () => {
    if (!form.monto_dop) return
    setLoading(true)
    try {
      const { data } = await cryptoApi.quote({
        monto_dop: parseFloat(form.monto_dop),
        crypto: form.crypto
      })
      setQuote(data)
    } catch (e) {
      alert(e.response?.data?.detail || 'Error al calcular cotización')
    } finally {
      setLoading(false)
    }
  }

  const saveQuote = async () => {
    if (!quote) return
    try {
      await cryptoApi.saveQuote({
        monto_dop: quote.monto_dop,
        crypto: quote.crypto
      })
      setQuote(null)
      setForm({ monto_dop: '', crypto: 'BTC' })
      fetchData()
    } catch (e) {
      console.error('Error saving quote:', e)
    }
  }

  // Sort prices: major cryptos first, then stablecoins
  const sortedPrices = prices?.prices ? Object.entries(prices.prices).sort((a, b) => {
    const order = ['BTC', 'ETH', 'SOL', 'BNB', 'XRP', 'ADA', 'DOGE', 'DOT', 'AVAX', 'MATIC', 'LINK', 'LTC', 'USDT', 'USDC']
    return order.indexOf(a[0]) - order.indexOf(b[0])
  }) : []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-text-primary flex items-center gap-3">
            <Bitcoin className="w-8 h-8 text-warning" />
            Crypto
          </h2>
          <p className="text-text-secondary">Cotizaciones informativas con precios en tiempo real</p>
        </div>
        <div className="flex items-center gap-4">
          {summary && (
            <div className="text-right">
              <p className="text-sm text-text-secondary">Hoy: {summary.cotizaciones} cotizaciones</p>
              <p className="text-lg font-bold text-text-primary">{formatCurrency(summary.volumen_dop)}</p>
            </div>
          )}
          <Button variant="ghost" onClick={refreshPrices} disabled={refreshing}>
            <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
          </Button>
        </div>
      </div>

      {/* Source Badge */}
      {prices && (
        <div className="flex items-center gap-2">
          <Badge variant="info">{prices.source}</Badge>
          <span className="text-xs text-text-muted">
            Actualizado: {new Date(prices.updated_at).toLocaleTimeString('es-DO')}
          </span>
          {prices.cached && <Badge variant="default">Cache</Badge>}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Calculator */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>
              <Calculator className="w-5 h-5 inline mr-2" />
              Nueva Cotización
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input
                label="Monto (RD$)"
                type="number"
                placeholder="5000"
                icon={DollarSign}
                value={form.monto_dop}
                onChange={(e) => setForm({ ...form, monto_dop: e.target.value })}
              />
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">Crypto</label>
                <select
                  className="input"
                  value={form.crypto}
                  onChange={(e) => setForm({ ...form, crypto: e.target.value })}
                >
                  {sortedPrices.map(([symbol, price]) => (
                    <option key={symbol} value={symbol}>
                      {CRYPTO_ICONS[symbol] || '●'} {symbol} - ${formatNumber(price)}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <Button onClick={calculateQuote} isLoading={loading} disabled={!form.monto_dop}>
              <Calculator className="w-4 h-4" />
              Calcular Cotización
            </Button>

            {quote && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="p-6 bg-bg-secondary rounded-xl border border-border mt-4"
              >
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div>
                    <p className="text-sm text-text-secondary">Cliente Entrega</p>
                    <p className="text-xl font-bold text-text-primary">{formatCurrency(quote.monto_dop)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Equivalente USD</p>
                    <p className="text-xl font-bold text-text-primary">${quote.monto_usd.toFixed(2)}</p>
                  </div>
                </div>
                <div className="p-4 bg-success/10 border border-success/20 rounded-xl mb-4">
                  <p className="text-sm text-success">Cliente Recibe</p>
                  <p className="text-3xl font-bold text-success">
                    {quote.cantidad_crypto.toFixed(8)} {quote.crypto}
                  </p>
                </div>
                <div className="flex flex-wrap justify-between gap-2 text-sm text-text-secondary mb-4">
                  <span>Precio {quote.crypto}: ${formatNumber(quote.precio_crypto)}</span>
                  {quote.change_24h !== undefined && (
                    <span className={quote.change_24h >= 0 ? 'text-success' : 'text-danger'}>
                      24h: {quote.change_24h >= 0 ? '+' : ''}{quote.change_24h.toFixed(2)}%
                    </span>
                  )}
                  <span>Margen: {quote.margin_percent}</span>
                  <span className="text-success font-medium">Ganancia: {formatCurrency(quote.ganancia_dop)}</span>
                </div>
                <div className="text-xs text-text-muted mb-4">
                  Fuente: {quote.source}
                </div>
                <Button className="w-full" onClick={saveQuote}>
                  <Save className="w-4 h-4" />
                  Guardar Cotización
                </Button>
              </motion.div>
            )}
          </CardContent>
        </Card>

        {/* Prices */}
        <Card>
          <CardHeader>
            <CardTitle>
              <TrendingUp className="w-5 h-5 inline mr-2" />
              Precios en Vivo
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 max-h-[500px] overflow-y-auto">
            {sortedPrices.map(([symbol, price]) => {
              const change = prices?.changes?.[symbol] || 0
              const isPositive = change >= 0

              return (
                <div
                  key={symbol}
                  className="flex items-center justify-between p-3 bg-bg-secondary rounded-xl hover:bg-bg-hover transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <span className="text-xl">{CRYPTO_ICONS[symbol] || '●'}</span>
                    <span className="font-medium text-text-primary">{symbol}</span>
                  </div>
                  <div className="text-right">
                    <p className="text-text-primary font-mono font-medium">
                      ${formatNumber(price)}
                    </p>
                    {change !== 0 && (
                      <p className={`text-xs flex items-center justify-end gap-1 ${isPositive ? 'text-success' : 'text-danger'}`}>
                        {isPositive ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                        {isPositive ? '+' : ''}{change.toFixed(2)}%
                      </p>
                    )}
                  </div>
                </div>
              )
            })}
            <div className="pt-3 border-t border-border text-center">
              <p className="text-xs text-text-muted">
                Tasa: 1 USD = {prices?.usd_dop_rate?.toFixed(2)} DOP
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* History */}
      <Card>
        <CardHeader>
          <CardTitle>Historial de Cotizaciones</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {history.length === 0 ? (
            <p className="p-6 text-text-secondary text-center">Sin cotizaciones guardadas</p>
          ) : (
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Fecha</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Monto DOP</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Crypto</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Cantidad</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Precio USD</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Ganancia</th>
                </tr>
              </thead>
              <tbody>
                {history.map((q) => (
                  <tr key={q.id} className="border-b border-border hover:bg-bg-hover">
                    <td className="p-4 text-sm">
                      {new Date(q.fecha).toLocaleDateString('es-DO', {
                        day: '2-digit',
                        month: 'short',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </td>
                    <td className="p-4">{formatCurrency(q.monto_dop)}</td>
                    <td className="p-4">
                      <Badge>
                        {CRYPTO_ICONS[q.crypto] || '●'} {q.crypto}
                      </Badge>
                    </td>
                    <td className="p-4 font-mono text-sm">{q.cantidad_crypto.toFixed(8)}</td>
                    <td className="p-4 text-text-secondary">${formatNumber(q.precio_crypto)}</td>
                    <td className="p-4 text-success font-medium">{formatCurrency(q.ganancia_dop)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
