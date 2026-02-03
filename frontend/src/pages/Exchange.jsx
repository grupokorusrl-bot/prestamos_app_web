import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  DollarSign,
  ArrowRightLeft,
  TrendingUp,
  TrendingDown,
  Calculator,
  Save,
  Settings,
  RefreshCw,
  Banknote,
  PiggyBank,
  BarChart3
} from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import Badge from '@/components/ui/Badge'
import { exchangeApi } from '@/lib/api'
import { formatCurrency, formatNumber } from '@/lib/utils'

export default function Exchange() {
  const [rates, setRates] = useState(null)
  const [todaySummary, setTodaySummary] = useState(null)
  const [weeklyStats, setWeeklyStats] = useState(null)
  const [history, setHistory] = useState([])
  const [quote, setQuote] = useState(null)
  const [loading, setLoading] = useState(true)
  const [calculating, setCalculating] = useState(false)
  const [showConfig, setShowConfig] = useState(false)

  const [form, setForm] = useState({
    tipo: 'compra',
    monto: '',
    moneda_origen: 'USD',
    cliente_nombre: '',
    cliente_telefono: ''
  })

  const [config, setConfig] = useState({
    margen_compra: 1.5,
    margen_venta: 2.0,
    tasa_compra_manual: null,
    tasa_venta_manual: null,
    usar_tasas_manuales: false
  })

  useEffect(() => {
    fetchData()
    // Actualizar tasas cada 5 minutos
    const interval = setInterval(fetchRates, 300000)
    return () => clearInterval(interval)
  }, [])

  const fetchData = async () => {
    try {
      const [ratesRes, todayRes, weeklyRes, historyRes, configRes] = await Promise.all([
        exchangeApi.getRates(),
        exchangeApi.getToday(),
        exchangeApi.getWeeklyStats(),
        exchangeApi.getHistory({ limit: 10 }),
        exchangeApi.getConfig()
      ])
      setRates(ratesRes.data)
      setTodaySummary(todayRes.data)
      setWeeklyStats(weeklyRes.data)
      setHistory(historyRes.data)
      setConfig(configRes.data)
    } catch (e) {
      console.error('Error fetching data:', e)
    } finally {
      setLoading(false)
    }
  }

  const fetchRates = async () => {
    try {
      const { data } = await exchangeApi.getRates()
      setRates(data)
    } catch (e) {}
  }

  const calculateQuote = async () => {
    if (!form.monto) return
    setCalculating(true)
    try {
      const { data } = await exchangeApi.calculate({
        tipo: form.tipo,
        monto: parseFloat(form.monto),
        moneda_origen: form.moneda_origen
      })
      setQuote(data)
    } catch (e) {
      alert(e.response?.data?.detail || 'Error al calcular')
    } finally {
      setCalculating(false)
    }
  }

  const saveTransaction = async () => {
    if (!quote) return
    try {
      await exchangeApi.saveTransaction({
        ...quote,
        cliente_nombre: form.cliente_nombre || null,
        cliente_telefono: form.cliente_telefono || null
      })
      setQuote(null)
      setForm({ ...form, monto: '', cliente_nombre: '', cliente_telefono: '' })
      fetchData()
    } catch (e) {
      alert('Error al guardar transacción')
    }
  }

  const updateConfig = async () => {
    try {
      await exchangeApi.updateConfig({
        margen_compra: config.margen_compra,
        margen_venta: config.margen_venta,
        tasa_compra_manual: config.tasa_compra_manual,
        tasa_venta_manual: config.tasa_venta_manual,
        usar_tasas_manuales: config.usar_tasas_manuales
      })
      alert('Configuración guardada correctamente')
      fetchRates()
    } catch (e) {
      alert('Error al actualizar configuración')
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-32 bg-bg-secondary rounded-xl animate-pulse" />
        <div className="grid grid-cols-2 gap-6">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-48 bg-bg-secondary rounded-xl animate-pulse" />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-text-primary flex items-center gap-3">
            <DollarSign className="w-8 h-8" />
            Cambio de Divisas
          </h2>
          <p className="text-text-secondary">Compra y venta de dólares USD/DOP</p>
        </div>
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={fetchRates}>
            <RefreshCw className="w-4 h-4" />
          </Button>
          <Button
            variant={showConfig ? "primary" : "secondary"}
            onClick={() => setShowConfig(!showConfig)}
            className={showConfig ? "bg-info hover:bg-info/80" : ""}
          >
            <Settings className="w-4 h-4" />
            {showConfig ? "Cerrar Configuración" : "Configurar Márgenes"}
          </Button>
        </div>
      </div>

      {/* Rates Display */}
      {rates && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="p-6 bg-gradient-to-br from-green-500/10 to-green-500/5 border border-green-500/20 rounded-2xl"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-green-400 text-sm font-medium">COMPRAMOS USD</span>
              <TrendingDown className="w-5 h-5 text-green-400" />
            </div>
            <p className="text-3xl font-bold text-text-primary">RD$ {formatNumber(rates.tasa_compra)}</p>
            <p className="text-xs text-text-muted mt-1">-{rates.margen_compra}% del mercado</p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="p-6 bg-gradient-to-br from-blue-500/10 to-blue-500/5 border border-blue-500/20 rounded-2xl"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-blue-400 text-sm font-medium">TASA MERCADO</span>
              <ArrowRightLeft className="w-5 h-5 text-blue-400" />
            </div>
            <p className="text-3xl font-bold text-text-primary">RD$ {formatNumber(rates.tasa_mercado)}</p>
            <p className="text-xs text-text-muted mt-1">Fuente: {rates.source}</p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="p-6 bg-gradient-to-br from-orange-500/10 to-orange-500/5 border border-orange-500/20 rounded-2xl"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-orange-400 text-sm font-medium">VENDEMOS USD</span>
              <TrendingUp className="w-5 h-5 text-orange-400" />
            </div>
            <p className="text-3xl font-bold text-text-primary">RD$ {formatNumber(rates.tasa_venta)}</p>
            <p className="text-xs text-text-muted mt-1">+{rates.margen_venta}% del mercado</p>
          </motion.div>
        </div>
      )}

      {/* Config Panel */}
      <AnimatePresence>
        {showConfig && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            <Card className="border-2 border-info/30">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Settings className="w-5 h-5 text-info" />
                  Configuración de Márgenes y Tasas
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* Modo de tasas */}
                <div className="flex gap-4 p-4 bg-bg-secondary rounded-xl">
                  <label className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="radio"
                      name="modo_tasas"
                      checked={!config.usar_tasas_manuales}
                      onChange={() => setConfig({ ...config, usar_tasas_manuales: false })}
                      className="w-4 h-4 accent-white"
                    />
                    <div>
                      <p className="text-text-primary font-medium">Tasas Automáticas</p>
                      <p className="text-xs text-text-secondary">Usar tasa del mercado + márgenes</p>
                    </div>
                  </label>
                  <label className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="radio"
                      name="modo_tasas"
                      checked={config.usar_tasas_manuales}
                      onChange={() => setConfig({ ...config, usar_tasas_manuales: true })}
                      className="w-4 h-4 accent-white"
                    />
                    <div>
                      <p className="text-text-primary font-medium">Tasas Manuales</p>
                      <p className="text-xs text-text-secondary">Definir tasas fijas de compra/venta</p>
                    </div>
                  </label>
                </div>

                {/* Márgenes automáticos */}
                {!config.usar_tasas_manuales && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="p-4 bg-green-500/5 border border-green-500/20 rounded-xl">
                      <label className="block text-sm font-medium text-green-400 mb-2">
                        Margen de Compra (%)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        min="0"
                        max="10"
                        className="input text-2xl font-bold text-center"
                        value={config.margen_compra}
                        onChange={(e) => setConfig({ ...config, margen_compra: parseFloat(e.target.value) || 0 })}
                      />
                      <p className="text-xs text-text-secondary mt-2 text-center">
                        Compras USD a <span className="text-green-400">{config.margen_compra}%</span> menos que el mercado
                      </p>
                      {rates && (
                        <p className="text-sm text-green-400 mt-2 text-center font-medium">
                          = RD$ {(rates.tasa_mercado * (1 - config.margen_compra / 100)).toFixed(2)}
                        </p>
                      )}
                    </div>

                    <div className="p-4 bg-orange-500/5 border border-orange-500/20 rounded-xl">
                      <label className="block text-sm font-medium text-orange-400 mb-2">
                        Margen de Venta (%)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        min="0"
                        max="10"
                        className="input text-2xl font-bold text-center"
                        value={config.margen_venta}
                        onChange={(e) => setConfig({ ...config, margen_venta: parseFloat(e.target.value) || 0 })}
                      />
                      <p className="text-xs text-text-secondary mt-2 text-center">
                        Vendes USD a <span className="text-orange-400">{config.margen_venta}%</span> más que el mercado
                      </p>
                      {rates && (
                        <p className="text-sm text-orange-400 mt-2 text-center font-medium">
                          = RD$ {(rates.tasa_mercado * (1 + config.margen_venta / 100)).toFixed(2)}
                        </p>
                      )}
                    </div>
                  </div>
                )}

                {/* Tasas manuales */}
                {config.usar_tasas_manuales && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="p-4 bg-green-500/5 border border-green-500/20 rounded-xl">
                      <label className="block text-sm font-medium text-green-400 mb-2">
                        Tasa de Compra (RD$ por USD)
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        className="input text-2xl font-bold text-center"
                        placeholder={rates?.tasa_mercado ? (rates.tasa_mercado * 0.985).toFixed(2) : "59.00"}
                        value={config.tasa_compra_manual || ''}
                        onChange={(e) => setConfig({ ...config, tasa_compra_manual: parseFloat(e.target.value) || null })}
                      />
                      <p className="text-xs text-text-secondary mt-2 text-center">
                        A cuánto <span className="text-green-400">compras</span> cada dólar
                      </p>
                    </div>

                    <div className="p-4 bg-orange-500/5 border border-orange-500/20 rounded-xl">
                      <label className="block text-sm font-medium text-orange-400 mb-2">
                        Tasa de Venta (RD$ por USD)
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        className="input text-2xl font-bold text-center"
                        placeholder={rates?.tasa_mercado ? (rates.tasa_mercado * 1.02).toFixed(2) : "61.00"}
                        value={config.tasa_venta_manual || ''}
                        onChange={(e) => setConfig({ ...config, tasa_venta_manual: parseFloat(e.target.value) || null })}
                      />
                      <p className="text-xs text-text-secondary mt-2 text-center">
                        A cuánto <span className="text-orange-400">vendes</span> cada dólar
                      </p>
                    </div>
                  </div>
                )}

                {/* Resumen de ganancia */}
                <div className="p-4 bg-success/10 border border-success/20 rounded-xl">
                  <div className="flex justify-between items-center">
                    <span className="text-text-primary">Spread (ganancia por dólar):</span>
                    <span className="text-2xl font-bold text-success">
                      RD$ {config.usar_tasas_manuales
                        ? ((config.tasa_venta_manual || 0) - (config.tasa_compra_manual || 0)).toFixed(2)
                        : rates ? (rates.tasa_mercado * (config.margen_compra + config.margen_venta) / 100).toFixed(2) : '0.00'
                      }
                    </span>
                  </div>
                </div>

                {/* Botón guardar */}
                <Button onClick={updateConfig} className="w-full" size="lg">
                  <Save className="w-5 h-5" />
                  Guardar Configuración
                </Button>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Calculator */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>
              <Calculator className="w-5 h-5 inline mr-2" />
              Nueva Operación
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Type Toggle */}
            <div className="flex gap-2 p-1 bg-bg-secondary rounded-xl">
              <button
                className={`flex-1 py-3 px-4 rounded-lg font-medium transition-all flex items-center justify-center gap-2 ${
                  form.tipo === 'compra'
                    ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                    : 'text-text-secondary hover:text-text-primary'
                }`}
                onClick={() => setForm({ ...form, tipo: 'compra', moneda_origen: 'USD' })}
              >
                <TrendingDown className="w-4 h-4" />
                Comprar USD
              </button>
              <button
                className={`flex-1 py-3 px-4 rounded-lg font-medium transition-all flex items-center justify-center gap-2 ${
                  form.tipo === 'venta'
                    ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30'
                    : 'text-text-secondary hover:text-text-primary'
                }`}
                onClick={() => setForm({ ...form, tipo: 'venta', moneda_origen: 'DOP' })}
              >
                <TrendingUp className="w-4 h-4" />
                Vender USD
              </button>
            </div>

            {/* Amount Input */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-2">
                  {form.tipo === 'compra' ? 'Cliente entrega (USD)' : 'Cliente entrega (RD$)'}
                </label>
                <div className="relative">
                  <span className="absolute left-4 top-1/2 -translate-y-1/2 text-text-muted">
                    {form.tipo === 'compra' ? '$' : 'RD$'}
                  </span>
                  <input
                    type="number"
                    className="input pl-14 text-xl font-bold"
                    placeholder="0.00"
                    value={form.monto}
                    onChange={(e) => setForm({ ...form, monto: e.target.value })}
                  />
                </div>
              </div>
              <div className="flex items-end">
                <Button
                  onClick={calculateQuote}
                  isLoading={calculating}
                  disabled={!form.monto}
                  className="w-full"
                >
                  <Calculator className="w-4 h-4" />
                  Calcular
                </Button>
              </div>
            </div>

            {/* Quote Result */}
            <AnimatePresence>
              {quote && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  className="p-6 bg-bg-secondary rounded-xl border border-border"
                >
                  <div className="grid grid-cols-2 gap-6 mb-4">
                    <div>
                      <p className="text-sm text-text-secondary">
                        {form.tipo === 'compra' ? 'Cliente entrega' : 'Cliente entrega'}
                      </p>
                      <p className="text-2xl font-bold text-text-primary">
                        {form.tipo === 'compra'
                          ? `$${formatNumber(quote.monto_usd)} USD`
                          : formatCurrency(quote.monto_dop)
                        }
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-text-secondary">
                        {form.tipo === 'compra' ? 'Cliente recibe' : 'Cliente recibe'}
                      </p>
                      <p className="text-2xl font-bold text-text-primary">
                        {form.tipo === 'compra'
                          ? formatCurrency(quote.monto_dop)
                          : `$${formatNumber(quote.monto_usd)} USD`
                        }
                      </p>
                    </div>
                  </div>

                  <div className="flex justify-between text-sm text-text-secondary mb-4">
                    <span>Tasa mercado: RD$ {formatNumber(quote.tasa_mercado)}</span>
                    <span>Tasa operación: RD$ {formatNumber(quote.tasa_operacion)}</span>
                  </div>

                  <div className="p-4 bg-success/10 border border-success/20 rounded-xl mb-4">
                    <div className="flex justify-between items-center">
                      <span className="text-success">Tu Ganancia</span>
                      <span className="text-2xl font-bold text-success">
                        {formatCurrency(quote.ganancia_dop)}
                      </span>
                    </div>
                  </div>

                  {/* Client Info */}
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <Input
                      label="Nombre Cliente (opcional)"
                      placeholder="Juan Pérez"
                      value={form.cliente_nombre}
                      onChange={(e) => setForm({ ...form, cliente_nombre: e.target.value })}
                    />
                    <Input
                      label="Teléfono (opcional)"
                      placeholder="809-555-1234"
                      value={form.cliente_telefono}
                      onChange={(e) => setForm({ ...form, cliente_telefono: e.target.value })}
                    />
                  </div>

                  <Button className="w-full" onClick={saveTransaction}>
                    <Save className="w-4 h-4" />
                    Confirmar Operación
                  </Button>
                </motion.div>
              )}
            </AnimatePresence>
          </CardContent>
        </Card>

        {/* Today Summary */}
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>
                <PiggyBank className="w-5 h-5 inline mr-2" />
                Resumen de Hoy
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">Operaciones</span>
                <Badge>{todaySummary?.operaciones || 0}</Badge>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">Compras</span>
                <span className="text-text-primary">${formatNumber(todaySummary?.compras?.total_usd || 0)} USD</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">Ventas</span>
                <span className="text-text-primary">${formatNumber(todaySummary?.ventas?.total_usd || 0)} USD</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">Balance USD</span>
                <span className={todaySummary?.balance_usd >= 0 ? 'text-success' : 'text-danger'}>
                  ${formatNumber(todaySummary?.balance_usd || 0)}
                </span>
              </div>
              <div className="pt-4 border-t border-border">
                <div className="flex justify-between items-center">
                  <span className="text-text-primary font-medium">Ganancia del Día</span>
                  <span className="text-2xl font-bold text-success">
                    {formatCurrency(todaySummary?.ganancia_total || 0)}
                  </span>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Weekly Stats */}
          {weeklyStats && (
            <Card>
              <CardHeader>
                <CardTitle>
                  <BarChart3 className="w-5 h-5 inline mr-2" />
                  Última Semana
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-text-secondary">Operaciones</span>
                  <span className="text-text-primary">{weeklyStats.total_operaciones}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-text-secondary">Volumen</span>
                  <span className="text-text-primary">${formatNumber(weeklyStats.volumen_usd)} USD</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-text-secondary">Promedio Diario</span>
                  <span className="text-success">{formatCurrency(weeklyStats.promedio_diario)}</span>
                </div>
                <div className="pt-3 border-t border-border">
                  <div className="flex justify-between items-center">
                    <span className="text-text-primary font-medium">Total Semanal</span>
                    <span className="text-xl font-bold text-success">
                      {formatCurrency(weeklyStats.ganancia_total)}
                    </span>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>

      {/* Transaction History */}
      <Card>
        <CardHeader>
          <CardTitle>Historial de Operaciones</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {history.length === 0 ? (
            <p className="p-6 text-text-secondary text-center">No hay operaciones registradas</p>
          ) : (
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Fecha</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Tipo</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Cliente</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">USD</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">DOP</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Tasa</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Ganancia</th>
                </tr>
              </thead>
              <tbody>
                {history.map((tx) => (
                  <tr key={tx.id} className="border-b border-border hover:bg-bg-hover">
                    <td className="p-4 text-sm">
                      {new Date(tx.created_at).toLocaleDateString('es-DO', {
                        day: '2-digit',
                        month: 'short',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </td>
                    <td className="p-4">
                      <Badge variant={tx.tipo === 'compra' ? 'success' : 'warning'}>
                        {tx.tipo === 'compra' ? 'Compra' : 'Venta'}
                      </Badge>
                    </td>
                    <td className="p-4">{tx.cliente_nombre || '-'}</td>
                    <td className="p-4 font-mono">${formatNumber(tx.monto_usd)}</td>
                    <td className="p-4">{formatCurrency(tx.monto_dop)}</td>
                    <td className="p-4 text-text-secondary">{formatNumber(tx.tasa_operacion)}</td>
                    <td className="p-4 text-success font-medium">{formatCurrency(tx.ganancia_dop)}</td>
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
