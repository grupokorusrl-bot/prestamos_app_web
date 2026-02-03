import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Bot,
  MessageSquare,
  Camera,
  CheckCircle,
  XCircle,
  Clock,
  Settings,
  Activity,
  TrendingUp,
  Eye,
  Phone,
  FileText,
  RefreshCw,
  Send,
  Zap,
  AlertTriangle
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import { whatsappBotApi } from '@/lib/api'

export default function BotDashboard() {
  const [sessions, setSessions] = useState([])
  const [ocrResults, setOcrResults] = useState([])
  const [stats, setStats] = useState(null)
  const [config, setConfig] = useState(null)
  const [selectedSession, setSelectedSession] = useState(null)
  const [activeTab, setActiveTab] = useState('sessions')
  const [loading, setLoading] = useState(true)
  const [testPhone, setTestPhone] = useState('')
  const [testMessage, setTestMessage] = useState('')

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [sessionsRes, statsRes, configRes] = await Promise.all([
        whatsappBotApi.getSessions(),
        whatsappBotApi.getStats(),
        whatsappBotApi.getConfig()
      ])
      setSessions(sessionsRes.data)
      setStats(statsRes.data)
      setConfig(configRes.data)
    } catch (error) {
      console.error('Error loading bot data:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadOcrResults = async () => {
    try {
      const response = await whatsappBotApi.getOcrResults()
      setOcrResults(response.data)
    } catch (error) {
      console.error('Error loading OCR results:', error)
    }
  }

  const loadSessionDetail = async (sessionId) => {
    try {
      const response = await whatsappBotApi.getSessionDetail(sessionId)
      setSelectedSession(response.data)
    } catch (error) {
      console.error('Error loading session detail:', error)
    }
  }

  const handleSendTestMessage = async () => {
    if (!testPhone || !testMessage) return
    try {
      await whatsappBotApi.sendTestMessage(testPhone, testMessage)
      setTestPhone('')
      setTestMessage('')
      alert('Mensaje de prueba enviado')
    } catch (error) {
      alert('Error enviando mensaje: ' + (error.response?.data?.detail || error.message))
    }
  }

  const getStateColor = (state) => {
    switch (state) {
      case 'completed': return 'text-success bg-success/10'
      case 'error': return 'text-danger bg-danger/10'
      case 'awaiting_cedula':
      case 'awaiting_amount':
      case 'confirming_loan': return 'text-warning bg-warning/10'
      default: return 'text-info bg-info/10'
    }
  }

  const getStateLabel = (state) => {
    const labels = {
      'idle': 'Inicio',
      'awaiting_cedula': 'Esperando Cedula',
      'processing_image': 'Procesando',
      'showing_profile': 'Mostrando Perfil',
      'awaiting_amount': 'Esperando Monto',
      'confirming_loan': 'Confirmando',
      'completed': 'Completado',
      'error': 'Error'
    }
    return labels[state] || state
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <RefreshCw className="w-8 h-8 animate-spin text-info" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text-primary flex items-center gap-3">
            <Bot className="w-8 h-8 text-success" />
            Bot WhatsApp
          </h1>
          <p className="text-text-secondary mt-1">
            Gestion de prestamos automatizados via WhatsApp
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            config?.bot_enabled ? 'bg-success/10 text-success' : 'bg-danger/10 text-danger'
          }`}>
            {config?.bot_enabled ? 'Bot Activo' : 'Bot Inactivo'}
          </span>
          <Button variant="ghost" onClick={loadData}>
            <RefreshCw className="w-4 h-4" />
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-info/10 flex items-center justify-center">
                <MessageSquare className="w-5 h-5 text-info" />
              </div>
              <div>
                <p className="text-2xl font-bold text-text-primary">{stats.total_sessions}</p>
                <p className="text-sm text-text-muted">Sesiones Totales</p>
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-success/10 flex items-center justify-center">
                <CheckCircle className="w-5 h-5 text-success" />
              </div>
              <div>
                <p className="text-2xl font-bold text-success">{stats.completed_sessions}</p>
                <p className="text-sm text-text-muted">Prestamos Creados</p>
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-purple-500/10 flex items-center justify-center">
                <TrendingUp className="w-5 h-5 text-purple-500" />
              </div>
              <div>
                <p className="text-2xl font-bold text-purple-500">{stats.conversion_rate}%</p>
                <p className="text-sm text-text-muted">Conversion</p>
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-warning/10 flex items-center justify-center">
                <Camera className="w-5 h-5 text-warning" />
              </div>
              <div>
                <p className="text-2xl font-bold text-warning">{stats.ocr_success_rate}%</p>
                <p className="text-sm text-text-muted">OCR Exitoso</p>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-border pb-3">
        <button
          onClick={() => setActiveTab('sessions')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'sessions'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <MessageSquare className="w-4 h-4 inline mr-2" />
          Sesiones
        </button>
        <button
          onClick={() => { setActiveTab('ocr'); loadOcrResults(); }}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'ocr'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <Camera className="w-4 h-4 inline mr-2" />
          Resultados OCR
        </button>
        <button
          onClick={() => setActiveTab('settings')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'settings'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <Settings className="w-4 h-4 inline mr-2" />
          Configuracion
        </button>
      </div>

      <AnimatePresence mode="wait">
        {activeTab === 'sessions' && (
          <motion.div
            key="sessions"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="grid grid-cols-1 lg:grid-cols-3 gap-6"
          >
            {/* Sessions List */}
            <Card className="lg:col-span-2 overflow-hidden">
              <div className="p-4 border-b border-border">
                <h3 className="font-semibold text-text-primary">Sesiones Recientes</h3>
              </div>

              <div className="divide-y divide-border max-h-[600px] overflow-y-auto">
                {sessions.map((session) => (
                  <div
                    key={session.id}
                    onClick={() => loadSessionDetail(session.id)}
                    className={`p-4 hover:bg-bg-hover cursor-pointer ${
                      selectedSession?.session?.id === session.id ? 'bg-info/5' : ''
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-3">
                        <Phone className="w-5 h-5 text-text-muted" />
                        <span className="font-medium text-text-primary">{session.phone_number}</span>
                      </div>
                      <span className={`px-2 py-1 rounded text-xs font-medium ${getStateColor(session.state)}`}>
                        {getStateLabel(session.state)}
                      </span>
                    </div>

                    <div className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-4 text-text-muted">
                        {session.extracted_cedula && (
                          <span className="font-mono">{session.extracted_cedula}</span>
                        )}
                        {session.loan_created && (
                          <span className="text-success flex items-center gap-1">
                            <CheckCircle className="w-3 h-3" />
                            Prestamo #{session.loan_id}
                          </span>
                        )}
                      </div>
                      <span className="text-text-muted">
                        {session.updated_at && new Date(session.updated_at).toLocaleTimeString('es-DO', {
                          hour: '2-digit',
                          minute: '2-digit'
                        })}
                      </span>
                    </div>
                  </div>
                ))}

                {sessions.length === 0 && (
                  <div className="p-8 text-center text-text-muted">
                    <Bot className="w-12 h-12 mx-auto mb-3 opacity-50" />
                    <p>No hay sesiones recientes</p>
                  </div>
                )}
              </div>
            </Card>

            {/* Session Detail */}
            <Card className="overflow-hidden">
              <div className="p-4 border-b border-border">
                <h3 className="font-semibold text-text-primary">Detalle de Sesion</h3>
              </div>

              {selectedSession ? (
                <div className="p-4 space-y-4">
                  <div className="space-y-3">
                    <div className="flex justify-between text-sm">
                      <span className="text-text-muted">Telefono:</span>
                      <span className="font-medium">{selectedSession.session.phone_number}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-text-muted">Estado:</span>
                      <span className={`px-2 py-0.5 rounded text-xs ${getStateColor(selectedSession.session.state)}`}>
                        {getStateLabel(selectedSession.session.state)}
                      </span>
                    </div>
                    {selectedSession.session.extracted_cedula && (
                      <div className="flex justify-between text-sm">
                        <span className="text-text-muted">Cedula:</span>
                        <span className="font-mono">{selectedSession.session.extracted_cedula}</span>
                      </div>
                    )}
                    {selectedSession.session.loan_id && (
                      <div className="flex justify-between text-sm">
                        <span className="text-text-muted">Prestamo:</span>
                        <span className="text-success font-medium">#{selectedSession.session.loan_id}</span>
                      </div>
                    )}
                  </div>

                  {/* Messages */}
                  {selectedSession.messages && selectedSession.messages.length > 0 && (
                    <div className="mt-4">
                      <h4 className="text-sm font-medium text-text-secondary mb-2">Mensajes</h4>
                      <div className="space-y-2 max-h-[300px] overflow-y-auto">
                        {selectedSession.messages.map((msg) => (
                          <div
                            key={msg.id}
                            className={`p-2 rounded-lg text-sm ${
                              msg.direction === 'incoming'
                                ? 'bg-bg-secondary text-text-primary'
                                : 'bg-success/10 text-success ml-4'
                            }`}
                          >
                            <p className="text-xs text-text-muted mb-1">
                              {msg.direction === 'incoming' ? 'Cliente' : 'Bot'}
                            </p>
                            <p className="whitespace-pre-wrap break-words">
                              {typeof msg.content === 'string' && msg.content.startsWith('{')
                                ? JSON.parse(msg.content)?.text?.body || msg.content
                                : msg.content}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* OCR Results */}
                  {selectedSession.ocr_results && selectedSession.ocr_results.length > 0 && (
                    <div className="mt-4">
                      <h4 className="text-sm font-medium text-text-secondary mb-2">Resultados OCR</h4>
                      {selectedSession.ocr_results.map((ocr) => (
                        <div key={ocr.id} className="p-3 rounded-lg bg-bg-secondary">
                          <div className="flex items-center justify-between mb-2">
                            <span className={`text-sm ${ocr.success ? 'text-success' : 'text-danger'}`}>
                              {ocr.success ? 'Exitoso' : 'Fallido'}
                            </span>
                            <span className="text-xs text-text-muted">{ocr.ocr_provider}</span>
                          </div>
                          {ocr.extracted_cedula && (
                            <p className="font-mono text-text-primary">{ocr.extracted_cedula}</p>
                          )}
                          {ocr.confidence_score > 0 && (
                            <p className="text-xs text-text-muted mt-1">
                              Confianza: {(ocr.confidence_score * 100).toFixed(0)}%
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <div className="p-8 text-center text-text-muted">
                  <Eye className="w-12 h-12 mx-auto mb-3 opacity-50" />
                  <p>Seleccione una sesion para ver detalles</p>
                </div>
              )}
            </Card>
          </motion.div>
        )}

        {activeTab === 'ocr' && (
          <motion.div
            key="ocr"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
          >
            <Card className="overflow-hidden">
              <div className="p-4 border-b border-border">
                <h3 className="font-semibold text-text-primary">Resultados de OCR</h3>
              </div>

              <div className="divide-y divide-border">
                {ocrResults.map((result) => (
                  <div key={result.id} className="p-4">
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-3">
                        {result.success ? (
                          <CheckCircle className="w-5 h-5 text-success" />
                        ) : (
                          <XCircle className="w-5 h-5 text-danger" />
                        )}
                        <span className="font-mono text-text-primary">
                          {result.extracted_cedula || 'No extraida'}
                        </span>
                      </div>
                      <div className="text-right">
                        <span className="text-sm text-text-muted">{result.ocr_provider}</span>
                        {result.confidence_score > 0 && (
                          <span className="ml-2 text-sm font-medium text-info">
                            {(result.confidence_score * 100).toFixed(0)}%
                          </span>
                        )}
                      </div>
                    </div>
                    {result.error_message && (
                      <p className="text-sm text-danger mt-1">{result.error_message}</p>
                    )}
                    <p className="text-xs text-text-muted mt-2">
                      {result.processed_at && new Date(result.processed_at).toLocaleString('es-DO')}
                    </p>
                  </div>
                ))}

                {ocrResults.length === 0 && (
                  <div className="p-8 text-center text-text-muted">
                    <Camera className="w-12 h-12 mx-auto mb-3 opacity-50" />
                    <p>No hay resultados de OCR</p>
                  </div>
                )}
              </div>
            </Card>
          </motion.div>
        )}

        {activeTab === 'settings' && (
          <motion.div
            key="settings"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="grid grid-cols-1 lg:grid-cols-2 gap-6"
          >
            {/* Configuration */}
            <Card className="p-6">
              <h3 className="font-semibold text-text-primary mb-4 flex items-center gap-2">
                <Settings className="w-5 h-5" />
                Configuracion del Bot
              </h3>

              {config && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 rounded-lg bg-bg-secondary">
                    <div>
                      <p className="font-medium text-text-primary">Estado del Bot</p>
                      <p className="text-sm text-text-muted">Activar o desactivar el bot</p>
                    </div>
                    <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                      config.bot_enabled ? 'bg-success text-white' : 'bg-danger/20 text-danger'
                    }`}>
                      {config.bot_enabled ? 'Activo' : 'Inactivo'}
                    </span>
                  </div>

                  <div className="p-4 rounded-lg bg-bg-secondary">
                    <p className="font-medium text-text-primary mb-2">Webhook URL</p>
                    <code className="text-sm text-info break-all">{config.webhook_url}</code>
                  </div>

                  <div className="flex items-center justify-between p-4 rounded-lg bg-bg-secondary">
                    <div>
                      <p className="font-medium text-text-primary">WhatsApp Phone ID</p>
                      <p className="text-sm text-text-muted">Configurado en Meta</p>
                    </div>
                    <span className="text-text-primary">
                      {config.whatsapp_phone_id ? '***configurado***' : 'No configurado'}
                    </span>
                  </div>

                  <div className="flex items-center justify-between p-4 rounded-lg bg-bg-secondary">
                    <div>
                      <p className="font-medium text-text-primary">Aprobacion Automatica</p>
                      <p className="text-sm text-text-muted">Aprobar prestamos sin revision</p>
                    </div>
                    <span className={`${config.auto_approval_enabled ? 'text-success' : 'text-text-muted'}`}>
                      {config.auto_approval_enabled ? 'Habilitado' : 'Deshabilitado'}
                    </span>
                  </div>

                  {config.auto_approval_max_amount && (
                    <div className="p-4 rounded-lg bg-warning/10 border border-warning/20">
                      <div className="flex items-center gap-2 mb-1">
                        <AlertTriangle className="w-4 h-4 text-warning" />
                        <span className="font-medium text-warning">Limite de Auto-Aprobacion</span>
                      </div>
                      <p className="text-sm text-text-muted">
                        Hasta RD$ {config.auto_approval_max_amount.toLocaleString()}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </Card>

            {/* Test Message */}
            <Card className="p-6">
              <h3 className="font-semibold text-text-primary mb-4 flex items-center gap-2">
                <Send className="w-5 h-5" />
                Enviar Mensaje de Prueba
              </h3>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    Numero de Telefono
                  </label>
                  <Input
                    placeholder="18095551234"
                    value={testPhone}
                    onChange={(e) => setTestPhone(e.target.value)}
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    Mensaje
                  </label>
                  <textarea
                    className="w-full p-3 rounded-lg border border-border bg-white text-text-primary resize-none"
                    rows={3}
                    placeholder="Mensaje de prueba..."
                    value={testMessage}
                    onChange={(e) => setTestMessage(e.target.value)}
                  />
                </div>

                <Button
                  onClick={handleSendTestMessage}
                  disabled={!testPhone || !testMessage}
                  className="w-full"
                >
                  <Send className="w-4 h-4 mr-2" />
                  Enviar Prueba
                </Button>

                <div className="p-4 rounded-lg bg-info/10 text-sm text-info">
                  <Zap className="w-4 h-4 inline mr-2" />
                  Asegurese de que el numero este registrado en WhatsApp y haya iniciado conversacion con el bot.
                </div>
              </div>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
