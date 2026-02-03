import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search,
  User,
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  CreditCard,
  DollarSign,
  BarChart3,
  Shield,
  Activity,
  Eye,
  FileText,
  RefreshCw
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import { creditBureauApi } from '@/lib/api'

export default function CreditBureau() {
  const [cedula, setCedula] = useState('')
  const [loading, setLoading] = useState(false)
  const [profile, setProfile] = useState(null)
  const [approval, setApproval] = useState(null)
  const [amount, setAmount] = useState('')
  const [queryHistory, setQueryHistory] = useState([])
  const [stats, setStats] = useState(null)
  const [activeTab, setActiveTab] = useState('lookup')

  useEffect(() => {
    loadStats()
    loadHistory()
  }, [])

  const loadStats = async () => {
    try {
      const response = await creditBureauApi.getStats()
      setStats(response.data)
    } catch (error) {
      console.error('Error loading stats:', error)
    }
  }

  const loadHistory = async () => {
    try {
      const response = await creditBureauApi.getQueryHistory(20)
      setQueryHistory(response.data)
    } catch (error) {
      console.error('Error loading history:', error)
    }
  }

  const formatCedula = (value) => {
    const digits = value.replace(/\D/g, '')
    if (digits.length <= 3) return digits
    if (digits.length <= 10) return `${digits.slice(0, 3)}-${digits.slice(3)}`
    return `${digits.slice(0, 3)}-${digits.slice(3, 10)}-${digits.slice(10, 11)}`
  }

  const handleCedulaChange = (e) => {
    const formatted = formatCedula(e.target.value)
    if (formatted.length <= 13) {
      setCedula(formatted)
    }
  }

  const handleLookup = async () => {
    if (cedula.length < 11) return
    setLoading(true)
    setProfile(null)
    setApproval(null)

    try {
      const response = await creditBureauApi.lookup(cedula)
      setProfile(response.data)
      loadHistory()
    } catch (error) {
      console.error('Error looking up cedula:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleCalculateApproval = async () => {
    if (!amount || !cedula) return
    setLoading(true)

    try {
      const response = await creditBureauApi.calculateApproval({
        cedula,
        requested_amount: parseFloat(amount.replace(/,/g, ''))
      })
      setApproval(response.data)
    } catch (error) {
      console.error('Error calculating approval:', error)
    } finally {
      setLoading(false)
    }
  }

  const getRiskColor = (level) => {
    switch (level) {
      case 'bajo': return 'text-success bg-success/10'
      case 'medio': return 'text-warning bg-warning/10'
      case 'alto': return 'text-danger bg-danger/10'
      default: return 'text-text-muted bg-bg-secondary'
    }
  }

  const getScoreColor = (score) => {
    if (score >= 700) return 'text-success'
    if (score >= 550) return 'text-warning'
    return 'text-danger'
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Credit Bureau</h1>
          <p className="text-text-secondary mt-1">
            Consulta el historial crediticio de la red
          </p>
        </div>

        {stats && (
          <div className="flex items-center gap-4 text-sm">
            <div className="text-center">
              <p className="text-2xl font-bold text-info">{stats.network_total_cedulas}</p>
              <p className="text-text-muted">Cedulas en Red</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-success">{stats.found_in_network_rate}%</p>
              <p className="text-text-muted">Encontradas</p>
            </div>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b border-border pb-3">
        <button
          onClick={() => setActiveTab('lookup')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'lookup'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <Search className="w-4 h-4 inline mr-2" />
          Consultar Cedula
        </button>
        <button
          onClick={() => setActiveTab('history')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'history'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <Clock className="w-4 h-4 inline mr-2" />
          Historial
        </button>
      </div>

      <AnimatePresence mode="wait">
        {activeTab === 'lookup' ? (
          <motion.div
            key="lookup"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="space-y-6"
          >
            {/* Search Card */}
            <Card className="p-6">
              <div className="flex gap-4">
                <div className="flex-1">
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    Numero de Cedula
                  </label>
                  <Input
                    placeholder="000-0000000-0"
                    value={cedula}
                    onChange={handleCedulaChange}
                    className="text-lg font-mono"
                  />
                </div>
                <div className="flex items-end">
                  <Button
                    onClick={handleLookup}
                    disabled={cedula.length < 11 || loading}
                    className="h-11 px-6"
                  >
                    {loading ? (
                      <RefreshCw className="w-5 h-5 animate-spin" />
                    ) : (
                      <>
                        <Search className="w-5 h-5 mr-2" />
                        Consultar
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </Card>

            {/* Profile Results */}
            {profile && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="grid grid-cols-1 lg:grid-cols-3 gap-6"
              >
                {/* Main Profile Card */}
                <Card className="p-6 lg:col-span-2">
                  <div className="flex items-start justify-between mb-6">
                    <div>
                      <div className="flex items-center gap-3 mb-2">
                        <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-info to-purple-500 flex items-center justify-center">
                          <User className="w-6 h-6 text-white" />
                        </div>
                        <div>
                          <h3 className="text-xl font-bold text-text-primary">
                            {profile.nombre || 'Cliente Nuevo'}
                          </h3>
                          <p className="text-text-muted font-mono">{profile.cedula}</p>
                        </div>
                      </div>
                    </div>

                    {profile.in_network && (
                      <span className={`px-3 py-1 rounded-full text-sm font-medium ${getRiskColor(profile.risk_level)}`}>
                        Riesgo {profile.risk_level?.charAt(0).toUpperCase() + profile.risk_level?.slice(1)}
                      </span>
                    )}
                  </div>

                  {profile.in_network ? (
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                      <div className="p-4 rounded-xl bg-bg-secondary">
                        <div className="flex items-center gap-2 mb-2">
                          <Activity className="w-4 h-4 text-info" />
                          <span className="text-sm text-text-muted">Score Red</span>
                        </div>
                        <p className={`text-2xl font-bold ${getScoreColor(profile.network_score)}`}>
                          {profile.network_score}
                        </p>
                      </div>

                      <div className="p-4 rounded-xl bg-bg-secondary">
                        <div className="flex items-center gap-2 mb-2">
                          <CreditCard className="w-4 h-4 text-warning" />
                          <span className="text-sm text-text-muted">Prestamos Activos</span>
                        </div>
                        <p className="text-2xl font-bold text-text-primary">
                          {profile.active_loans}
                        </p>
                      </div>

                      <div className="p-4 rounded-xl bg-bg-secondary">
                        <div className="flex items-center gap-2 mb-2">
                          <CheckCircle className="w-4 h-4 text-success" />
                          <span className="text-sm text-text-muted">Pagos a Tiempo</span>
                        </div>
                        <p className="text-2xl font-bold text-success">
                          {profile.on_time_rate?.toFixed(1)}%
                        </p>
                      </div>

                      <div className="p-4 rounded-xl bg-bg-secondary">
                        <div className="flex items-center gap-2 mb-2">
                          <Shield className="w-4 h-4 text-purple-500" />
                          <span className="text-sm text-text-muted">Prestamistas</span>
                        </div>
                        <p className="text-2xl font-bold text-text-primary">
                          {profile.total_lenders}
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="text-center py-8">
                      <div className="w-16 h-16 rounded-full bg-info/10 flex items-center justify-center mx-auto mb-4">
                        <User className="w-8 h-8 text-info" />
                      </div>
                      <h4 className="text-lg font-semibold text-text-primary mb-2">
                        Cliente Nuevo en la Red
                      </h4>
                      <p className="text-text-muted">
                        Esta cedula no tiene historial crediticio en la red.
                        Se aplicaran condiciones conservadoras para nuevos clientes.
                      </p>
                    </div>
                  )}

                  {/* History Summary */}
                  {profile.history_summary && profile.history_summary.length > 0 && (
                    <div className="mt-6">
                      <h4 className="text-sm font-semibold text-text-secondary mb-3">
                        Historial de Prestamos
                      </h4>
                      <div className="space-y-2">
                        {profile.history_summary.map((h, i) => (
                          <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-bg-secondary">
                            <div className="flex items-center gap-3">
                              <span className={`w-2 h-2 rounded-full ${
                                h.status === 'completed' ? 'bg-success' :
                                h.status === 'active' ? 'bg-info' : 'bg-danger'
                              }`} />
                              <span className="text-sm text-text-primary">
                                {h.amount_range} - {h.frequency}
                              </span>
                            </div>
                            <span className={`text-sm font-medium ${
                              h.behavior === 'excelente' ? 'text-success' :
                              h.behavior === 'bueno' ? 'text-info' :
                              h.behavior === 'regular' ? 'text-warning' : 'text-danger'
                            }`}>
                              {h.on_time_rate?.toFixed(0)}% a tiempo
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </Card>

                {/* Approval Calculator */}
                <Card className="p-6">
                  <h4 className="font-semibold text-text-primary mb-4 flex items-center gap-2">
                    <DollarSign className="w-5 h-5 text-success" />
                    Calcular Aprobacion
                  </h4>

                  {profile.recommendation && (
                    <div className="mb-4 p-4 rounded-xl bg-success/10 border border-success/20">
                      <p className="text-sm text-text-muted mb-1">Monto Maximo Sugerido</p>
                      <p className="text-2xl font-bold text-success">
                        RD$ {profile.recommendation.max_amount?.toLocaleString()}
                      </p>
                    </div>
                  )}

                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-text-secondary mb-2">
                        Monto Solicitado
                      </label>
                      <Input
                        type="text"
                        placeholder="15,000"
                        value={amount}
                        onChange={(e) => setAmount(e.target.value.replace(/[^\d,]/g, ''))}
                      />
                    </div>

                    <Button
                      onClick={handleCalculateApproval}
                      disabled={!amount || loading}
                      className="w-full"
                      variant="success"
                    >
                      Calcular Aprobacion
                    </Button>
                  </div>

                  {/* Approval Result */}
                  {approval && (
                    <motion.div
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="mt-6 space-y-4"
                    >
                      <div className={`p-4 rounded-xl ${approval.approved ? 'bg-success/10' : 'bg-danger/10'}`}>
                        <div className="flex items-center gap-2 mb-2">
                          {approval.approved ? (
                            <CheckCircle className="w-5 h-5 text-success" />
                          ) : (
                            <XCircle className="w-5 h-5 text-danger" />
                          )}
                          <span className={`font-semibold ${approval.approved ? 'text-success' : 'text-danger'}`}>
                            {approval.approved ? 'APROBADO' : 'NO APROBADO'}
                          </span>
                        </div>
                        <p className="text-sm text-text-muted">{approval.reason}</p>
                      </div>

                      {approval.approved && approval.suggested_terms && (
                        <div className="space-y-2">
                          <p className="text-sm font-medium text-text-secondary">Terminos Sugeridos:</p>
                          {approval.suggested_terms.map((term, i) => (
                            <div key={i} className="p-3 rounded-lg bg-bg-secondary text-sm">
                              <div className="flex justify-between mb-1">
                                <span className="text-text-muted capitalize">{term.frecuencia}</span>
                                <span className="font-medium text-text-primary">{term.tasa}%</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-text-muted">{term.periodos} cuotas</span>
                                <span className="font-semibold text-success">
                                  RD$ {term.cuota?.toLocaleString()}
                                </span>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}

                      {approval.conditions && approval.conditions.length > 0 && (
                        <div className="space-y-2">
                          <p className="text-sm font-medium text-text-secondary">Condiciones:</p>
                          <ul className="space-y-1">
                            {approval.conditions.map((c, i) => (
                              <li key={i} className="flex items-start gap-2 text-sm text-text-muted">
                                <AlertTriangle className="w-4 h-4 text-warning flex-shrink-0 mt-0.5" />
                                {c}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </motion.div>
                  )}
                </Card>
              </motion.div>
            )}
          </motion.div>
        ) : (
          <motion.div
            key="history"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
          >
            <Card className="overflow-hidden">
              <div className="p-4 border-b border-border flex items-center justify-between">
                <h3 className="font-semibold text-text-primary">
                  Historial de Consultas
                </h3>
                <Button variant="ghost" size="sm" onClick={loadHistory}>
                  <RefreshCw className="w-4 h-4" />
                </Button>
              </div>

              <div className="divide-y divide-border">
                {queryHistory.map((query) => (
                  <div key={query.id} className="p-4 flex items-center justify-between hover:bg-bg-hover">
                    <div className="flex items-center gap-4">
                      <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                        query.found_in_network ? 'bg-success/10' : 'bg-warning/10'
                      }`}>
                        {query.found_in_network ? (
                          <CheckCircle className="w-5 h-5 text-success" />
                        ) : (
                          <AlertTriangle className="w-5 h-5 text-warning" />
                        )}
                      </div>
                      <div>
                        <p className="font-mono text-text-primary">{query.cedula}</p>
                        <p className="text-sm text-text-muted">
                          {new Date(query.queried_at).toLocaleDateString('es-DO', {
                            day: '2-digit',
                            month: 'short',
                            year: 'numeric',
                            hour: '2-digit',
                            minute: '2-digit'
                          })}
                        </p>
                      </div>
                    </div>

                    <div className="text-right">
                      {query.found_in_network ? (
                        <>
                          <p className={`font-semibold ${getScoreColor(query.network_score_at_query)}`}>
                            Score: {query.network_score_at_query}
                          </p>
                          <span className={`text-xs px-2 py-0.5 rounded ${getRiskColor(query.risk_level_at_query)}`}>
                            {query.risk_level_at_query}
                          </span>
                        </>
                      ) : (
                        <span className="text-sm text-text-muted">Nuevo en red</span>
                      )}
                    </div>
                  </div>
                ))}

                {queryHistory.length === 0 && (
                  <div className="p-8 text-center text-text-muted">
                    <FileText className="w-12 h-12 mx-auto mb-3 opacity-50" />
                    <p>No hay consultas recientes</p>
                  </div>
                )}
              </div>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
