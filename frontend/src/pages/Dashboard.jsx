import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Users, Wallet, AlertTriangle, DollarSign, TrendingUp,
  ChevronRight, Clock, CheckCircle, Phone, Plus, ArrowUpRight, Sparkles,
  User, Search, Command
} from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent, StatCard } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import PageTransition, { StaggerContainer, StaggerItem } from '@/components/ui/PageTransition'
import { formatCurrency, formatNumber, formatPhone } from '@/lib/utils'
import { reportsApi, paymentsApi, clientsApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'

function ActionableItem({ title, subtitle, value, status, onClick, onQuickPay, delay = 0 }) {
  const [paying, setPaying] = useState(false)

  return (
    <motion.div
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay, duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
      className="flex items-center gap-3 p-4 hover:bg-bg-hover/50 rounded-xl transition-all group"
    >
      <button
        onClick={onClick}
        className="flex-1 flex items-center gap-4 text-left min-w-0"
      >
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-text-primary truncate group-hover:text-info transition-colors">{title}</p>
          <p className="text-sm text-text-secondary truncate">{subtitle}</p>
        </div>
        <div className="text-right flex-shrink-0">
          <p className="font-bold text-text-primary">{value}</p>
          {status && <Badge variant={status.variant} size="sm" className="mt-1">{status.label}</Badge>}
        </div>
      </button>
      {onQuickPay && (
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          disabled={paying}
          onClick={async (e) => {
            e.stopPropagation()
            setPaying(true)
            await onQuickPay()
            setPaying(false)
          }}
          className="px-3 py-2 bg-success hover:bg-success/90 text-white rounded-xl text-sm font-semibold flex items-center gap-1.5 transition-colors disabled:opacity-50"
        >
          {paying ? (
            <motion.div animate={{ rotate: 360 }} transition={{ duration: 1, repeat: Infinity }}>
              <DollarSign className="w-4 h-4" />
            </motion.div>
          ) : (
            <>
              <DollarSign className="w-4 h-4" />
              Cobrar
            </>
          )}
        </motion.button>
      )}
      <ChevronRight className="w-5 h-5 text-text-muted flex-shrink-0" />
    </motion.div>
  )
}

// Quick Actions Component
function QuickActions({ navigate }) {
  const openCommandPalette = () => {
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', metaKey: true }))
  }

  const actions = [
    { icon: User, label: 'Nuevo Cliente', path: '/clients/new', color: 'bg-orange-500' },
    { icon: Wallet, label: 'Nuevo Prestamo', path: '/loans/new', color: 'bg-blue-500' },
    { icon: Search, label: 'Buscar', action: openCommandPalette, color: 'bg-purple-500' },
  ]

  return (
    <div className="flex gap-3">
      {actions.map((action, index) => (
        <motion.button
          key={action.label}
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: index * 0.1 }}
          whileHover={{ scale: 1.02, y: -2 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => action.action ? action.action() : navigate(action.path)}
          className="flex-1 flex items-center justify-center gap-2 p-4 bg-white border border-border rounded-2xl hover:border-border-hover hover:shadow-soft transition-all"
        >
          <div className={`w-10 h-10 rounded-xl ${action.color} flex items-center justify-center`}>
            <action.icon className="w-5 h-5 text-white" />
          </div>
          <span className="font-semibold text-text-primary hidden sm:inline">{action.label}</span>
        </motion.button>
      ))}
      <motion.button
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ delay: 0.3 }}
        whileHover={{ scale: 1.02 }}
        onClick={openCommandPalette}
        className="hidden md:flex items-center gap-2 px-4 py-2 bg-bg-secondary border border-border rounded-xl text-text-muted text-sm"
      >
        <Command className="w-4 h-4" />
        <span>Cmd+K</span>
      </motion.button>
    </div>
  )
}

export default function Dashboard() {
  const navigate = useNavigate()
  const toast = useToast()
  const [data, setData] = useState(null)
  const [dueToday, setDueToday] = useState(null)
  const [overdue, setOverdue] = useState(null)
  const [recentClients, setRecentClients] = useState([])
  const [loading, setLoading] = useState(true)

  const handleQuickPay = async (cuota) => {
    try {
      await paymentsApi.register({
        loan_id: cuota.loan_id,
        monto: cuota.monto,
        metodo: 'efectivo'
      })
      toast.success('Pago registrado', `${formatCurrency(cuota.monto)} cobrado a ${cuota.cliente_nombre}`)
      fetchData() // Refresh
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'Error al registrar pago')
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const [dashboardRes, dueRes, overdueRes, clientsRes] = await Promise.all([
        reportsApi.getDashboard(),
        paymentsApi.getDueToday(),
        paymentsApi.getOverdue(),
        clientsApi.search({ per_page: 5, order_by: 'fecha_registro', order_dir: 'desc' })
      ])
      setData(dashboardRes.data)
      setDueToday(dueRes.data)
      setOverdue(overdueRes.data)
      setRecentClients(clientsRes.data.clients)
    } catch (error) {
      console.error('Error fetching dashboard:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-32 skeleton rounded-2xl" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-80 skeleton rounded-2xl" />
          <div className="h-80 skeleton rounded-2xl" />
        </div>
      </div>
    )
  }

  const todayDueCount = dueToday?.cantidad || 0
  const overdueCount = overdue?.total_vencidas || 0

  // Get current hour for greeting
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Buenos dias' : hour < 18 ? 'Buenas tardes' : 'Buenas noches'

  return (
    <PageTransition>
      <div className="space-y-8">
        {/* Welcome Header */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-3xl font-bold text-text-primary tracking-tight flex items-center gap-2">
                {greeting}
                <motion.span
                  animate={{ rotate: [0, 14, -8, 14, -4, 10, 0] }}
                  transition={{ duration: 2, delay: 0.5 }}
                >
                  <Sparkles className="w-6 h-6 text-warning" />
                </motion.span>
              </h1>
              <p className="text-text-secondary mt-1">Resumen de actividad del dia</p>
            </div>
          </div>
          {/* Quick Actions */}
          <QuickActions navigate={navigate} />
        </motion.div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            icon={DollarSign}
            label="Recaudado Hoy"
            value={formatCurrency(data?.cobranza?.recaudado_hoy || 0)}
            change={`${data?.cobranza?.pagos_hoy || 0} pagos`}
            changeType="neutral"
            color="success"
            delay={0}
            onClick={() => navigate('/payments')}
          />
          <StatCard
            icon={Clock}
            label="Vencen Hoy"
            value={todayDueCount}
            change="cuotas pendientes"
            changeType="neutral"
            color="warning"
            delay={0.1}
            onClick={() => navigate('/payments')}
          />
          <StatCard
            icon={AlertTriangle}
            label="Mora Pendiente"
            value={formatCurrency(data?.cobranza?.mora_pendiente || 0)}
            change={`${overdueCount} vencidos`}
            changeType={overdueCount > 0 ? 'negative' : 'neutral'}
            color="danger"
            delay={0.2}
            onClick={() => navigate('/payments')}
          />
          <StatCard
            icon={Users}
            label="Clientes Activos"
            value={formatNumber(data?.clientes?.total || 0)}
            change={`+${data?.clientes?.nuevos_hoy || 0} hoy`}
            changeType={data?.clientes?.nuevos_hoy > 0 ? 'positive' : 'neutral'}
            color="info"
            delay={0.3}
            onClick={() => navigate('/clients')}
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Due Today */}
          <Card delay={0.2} className="overflow-hidden">
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-warning/10">
                  <Clock className="w-5 h-5 text-warning" />
                </div>
                <div>
                  <CardTitle>Cobrar Hoy</CardTitle>
                  <p className="text-sm text-text-muted">Cuotas que vencen hoy</p>
                </div>
              </div>
              {todayDueCount > 0 && (
                <Badge variant="warning" pulse>{todayDueCount}</Badge>
              )}
            </CardHeader>
            <CardContent className="p-0">
              {!dueToday?.cuotas?.length ? (
                <div className="p-10 text-center">
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                    className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-success/10 flex items-center justify-center"
                  >
                    <CheckCircle className="w-8 h-8 text-success" />
                  </motion.div>
                  <p className="font-medium text-text-primary">Todo al dia</p>
                  <p className="text-sm text-text-secondary mt-1">No hay cuotas pendientes para hoy</p>
                </div>
              ) : (
                <div className="divide-y divide-border/50">
                  {dueToday.cuotas.slice(0, 5).map((cuota, i) => (
                    <ActionableItem
                      key={i}
                      title={cuota.cliente_nombre}
                      subtitle={`Prestamo #${cuota.loan_id} - Cuota ${cuota.cuota}`}
                      value={formatCurrency(cuota.monto)}
                      delay={i * 0.05}
                      onClick={() => navigate(`/loans/${cuota.loan_id}`)}
                      onQuickPay={() => handleQuickPay(cuota)}
                    />
                  ))}
                  {dueToday.cuotas.length > 5 && (
                    <motion.button
                      whileHover={{ backgroundColor: 'rgba(59, 130, 246, 0.05)' }}
                      onClick={() => navigate('/payments')}
                      className="w-full p-4 text-sm text-info font-semibold flex items-center justify-center gap-2"
                    >
                      Ver {dueToday.cuotas.length - 5} mas
                      <ArrowUpRight className="w-4 h-4" />
                    </motion.button>
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Overdue */}
          <Card delay={0.3} className={overdueCount > 0 ? 'border-danger/30 bg-danger/[0.02]' : ''}>
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className={`p-2.5 rounded-xl ${overdueCount > 0 ? 'bg-danger/10' : 'bg-bg-secondary'}`}>
                  <AlertTriangle className={`w-5 h-5 ${overdueCount > 0 ? 'text-danger' : 'text-text-muted'}`} />
                </div>
                <div>
                  <CardTitle className={overdueCount > 0 ? 'text-danger' : ''}>
                    Cuotas Vencidas
                  </CardTitle>
                  <p className="text-sm text-text-muted">Requieren atencion inmediata</p>
                </div>
              </div>
              {overdueCount > 0 && (
                <Badge variant="danger" pulse>{overdueCount}</Badge>
              )}
            </CardHeader>
            <CardContent className="p-0">
              {!overdue?.cuotas?.length ? (
                <div className="p-10 text-center">
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                    className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-success/10 flex items-center justify-center"
                  >
                    <CheckCircle className="w-8 h-8 text-success" />
                  </motion.div>
                  <p className="font-medium text-text-primary">Excelente</p>
                  <p className="text-sm text-text-secondary mt-1">Sin cuotas vencidas</p>
                </div>
              ) : (
                <div className="divide-y divide-border/50">
                  {overdue.cuotas.slice(0, 5).map((cuota, i) => (
                    <ActionableItem
                      key={i}
                      title={cuota.cliente_nombre}
                      subtitle={
                        <span className="flex items-center gap-1.5">
                          <Phone className="w-3 h-3" />
                          {formatPhone(cuota.telefono) || 'Sin telefono'}
                        </span>
                      }
                      value={formatCurrency(cuota.monto)}
                      status={{ variant: 'danger', label: `${cuota.dias_atraso}d` }}
                      delay={i * 0.05}
                      onClick={() => navigate(`/loans/${cuota.loan_id}`)}
                      onQuickPay={() => handleQuickPay(cuota)}
                    />
                  ))}
                  {overdue.cuotas.length > 5 && (
                    <motion.button
                      whileHover={{ backgroundColor: 'rgba(239, 68, 68, 0.05)' }}
                      onClick={() => navigate('/payments')}
                      className="w-full p-4 text-sm text-danger font-semibold flex items-center justify-center gap-2"
                    >
                      Ver {overdue.cuotas.length - 5} mas
                      <ArrowUpRight className="w-4 h-4" />
                    </motion.button>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Recent Clients */}
        <Card delay={0.4}>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-info/10">
                <Users className="w-5 h-5 text-info" />
              </div>
              <div>
                <CardTitle>Clientes Recientes</CardTitle>
                <p className="text-sm text-text-muted">Ultimos registros</p>
              </div>
            </div>
            <Button size="sm" variant="secondary" onClick={() => navigate('/clients/new')}>
              <Plus className="w-4 h-4" />
              Nuevo
            </Button>
          </CardHeader>
          <CardContent className="p-0">
            {recentClients.length === 0 ? (
              <div className="p-10 text-center">
                <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-bg-secondary flex items-center justify-center">
                  <Users className="w-8 h-8 text-text-muted" />
                </div>
                <p className="font-medium text-text-primary">Sin clientes</p>
                <p className="text-sm text-text-secondary mt-1 mb-4">No hay clientes registrados aun</p>
                <Button onClick={() => navigate('/clients/new')}>
                  <Plus className="w-4 h-4" />
                  Agregar primer cliente
                </Button>
              </div>
            ) : (
              <div className="divide-y divide-border/50">
                {recentClients.map((client, index) => (
                  <motion.div
                    key={client.id}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.05, duration: 0.3 }}
                    className="flex items-center gap-4 p-4 hover:bg-bg-hover/50 transition-colors"
                  >
                    <button
                      onClick={() => navigate(`/clients/${client.id}`)}
                      className="flex-1 flex items-center gap-4 text-left min-w-0 group"
                    >
                      <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-bg-secondary to-bg-hover flex items-center justify-center border border-border flex-shrink-0">
                        <span className="text-lg font-bold text-text-secondary">
                          {client.nombre[0]}
                        </span>
                      </div>
                      <div className="min-w-0">
                        <p className="font-semibold text-text-primary truncate group-hover:text-info transition-colors">
                          {client.nombre} {client.apellido}
                        </p>
                        <p className="text-sm text-text-secondary">
                          Score: <span className="font-medium">{client.score_interno}</span>
                        </p>
                      </div>
                    </button>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => navigate(`/loans/new?client=${client.id}`)}
                    >
                      <Wallet className="w-4 h-4" />
                      <span className="hidden sm:inline">Prestamo</span>
                    </Button>
                  </motion.div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </PageTransition>
  )
}
