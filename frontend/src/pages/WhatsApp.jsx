import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { MessageSquare, User, Clock, Send, X, Phone, AlertTriangle } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { whatsappApi } from '@/lib/api'
import { formatCurrency, formatPhone } from '@/lib/utils'

export default function WhatsApp() {
  const [queue, setQueue] = useState([])
  const [stats, setStats] = useState(null)
  const [selectedTicket, setSelectedTicket] = useState(null)
  const [conversation, setConversation] = useState(null)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 15000)
    return () => clearInterval(interval)
  }, [])

  const fetchData = async () => {
    try {
      const [queueRes, statsRes] = await Promise.all([
        whatsappApi.getQueue(),
        whatsappApi.getQueueStats()
      ])
      setQueue(queueRes.data)
      setStats(statsRes.data)
    } catch (e) {} finally { setLoading(false) }
  }

  const takeCase = async (ticketId) => {
    try {
      await whatsappApi.takeCase(ticketId)
      const ticket = queue.find(q => q.ticket_id === ticketId)
      setSelectedTicket(ticket)
      loadConversation(ticket.client_id)
      fetchData()
    } catch (e) { alert('Error al tomar caso') }
  }

  const loadConversation = async (clientId) => {
    try {
      const { data } = await whatsappApi.getConversation(clientId)
      setConversation(data)
    } catch (e) {}
  }

  const sendReply = async () => {
    if (!message.trim() || !selectedTicket) return
    setSending(true)
    try {
      await whatsappApi.reply(selectedTicket.ticket_id, message)
      setMessage('')
      loadConversation(selectedTicket.client_id)
    } catch (e) { alert('Error al enviar') }
    finally { setSending(false) }
  }

  const closeCase = async () => {
    if (!selectedTicket) return
    const resolution = prompt('Resolución del caso:')
    if (resolution) {
      try {
        await whatsappApi.closeCase(selectedTicket.ticket_id, resolution)
        setSelectedTicket(null)
        setConversation(null)
        fetchData()
      } catch (e) {}
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-text-primary">Centro de Atención</h2>
          <p className="text-text-secondary">Gestiona conversaciones de WhatsApp</p>
        </div>
        {stats && (
          <div className="flex gap-4">
            <Badge variant="warning">{stats.pendientes} en cola</Badge>
            <Badge variant="info">{stats.en_atencion} en atención</Badge>
            <Badge variant="success">{stats.cerrados_hoy} cerrados hoy</Badge>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[calc(100vh-220px)]">
        {/* Queue */}
        <Card className="overflow-hidden flex flex-col">
          <CardHeader className="flex-shrink-0">
            <CardTitle>Cola de Espera ({queue.length})</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto p-0">
            {queue.length === 0 ? (
              <div className="p-6 text-center text-text-secondary">
                <MessageSquare className="w-12 h-12 mx-auto mb-2 opacity-50" />
                <p>No hay clientes en espera</p>
              </div>
            ) : (
              <div className="divide-y divide-border">
                {queue.map(ticket => (
                  <div
                    key={ticket.ticket_id}
                    className="p-4 hover:bg-bg-hover cursor-pointer transition-colors"
                    onClick={() => takeCase(ticket.ticket_id)}
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-medium text-text-primary">{ticket.cliente_nombre}</p>
                        <p className="text-sm text-text-secondary">{formatPhone(ticket.telefono)}</p>
                      </div>
                      <Badge variant={ticket.priority > 1 ? 'danger' : 'default'}>
                        {Math.round(ticket.minutos_espera)} min
                      </Badge>
                    </div>
                    <p className="text-sm text-text-muted mt-2">{ticket.reason}</p>
                    {ticket.mora_total > 0 && (
                      <p className="text-sm text-danger mt-1 flex items-center gap-1">
                        <AlertTriangle className="w-3 h-3" />
                        Mora: {formatCurrency(ticket.mora_total)}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Conversation */}
        <Card className="lg:col-span-2 overflow-hidden flex flex-col">
          {!selectedTicket ? (
            <div className="flex-1 flex items-center justify-center text-text-secondary">
              <div className="text-center">
                <MessageSquare className="w-16 h-16 mx-auto mb-4 opacity-50" />
                <p>Selecciona un caso de la cola para atender</p>
              </div>
            </div>
          ) : (
            <>
              <CardHeader className="flex-shrink-0 flex items-center justify-between">
                <div>
                  <CardTitle>{conversation?.client?.nombre}</CardTitle>
                  <p className="text-sm text-text-secondary">{formatPhone(conversation?.client?.telefono)}</p>
                </div>
                <div className="flex gap-2">
                  <Button variant="danger" size="sm" onClick={closeCase}>Cerrar Caso</Button>
                  <Button variant="ghost" size="sm" onClick={() => { setSelectedTicket(null); setConversation(null) }}>
                    <X className="w-4 h-4" />
                  </Button>
                </div>
              </CardHeader>

              {/* Mora info */}
              {conversation?.mora_info && conversation.mora_info.mora_total > 0 && (
                <div className="px-6 py-3 bg-danger/10 border-b border-danger/20">
                  <div className="flex justify-between text-sm">
                    <span className="text-danger">Cuotas vencidas: {formatCurrency(conversation.mora_info.cuotas_vencidas)}</span>
                    <span className="text-danger font-medium">Mora: {formatCurrency(conversation.mora_info.mora_total)}</span>
                  </div>
                </div>
              )}

              {/* Messages */}
              <CardContent className="flex-1 overflow-y-auto space-y-3 bg-bg-primary/50">
                {conversation?.messages?.map((msg, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`flex ${msg.direction === 'out' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div className={`max-w-[70%] p-3 rounded-xl ${
                      msg.direction === 'out'
                        ? msg.sender_type === 'human' ? 'bg-info text-text-primary' : 'bg-bg-secondary'
                        : 'bg-bg-hover'
                    }`}>
                      <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                      <p className="text-xs text-text-muted mt-1">
                        {msg.sender_type === 'bot' ? '🤖 Bot' : msg.sender_type === 'human' ? '👤 Tú' : '📱 Cliente'}
                        {' · '}{new Date(msg.timestamp).toLocaleTimeString('es-DO', { hour: '2-digit', minute: '2-digit' })}
                      </p>
                    </div>
                  </motion.div>
                ))}
              </CardContent>

              {/* Input */}
              <div className="p-4 border-t border-border flex gap-3">
                <input
                  className="input flex-1"
                  placeholder="Escribe tu respuesta..."
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && sendReply()}
                />
                <Button onClick={sendReply} isLoading={sending} disabled={!message.trim()}>
                  <Send className="w-4 h-4" />
                </Button>
              </div>
            </>
          )}
        </Card>
      </div>
    </div>
  )
}
