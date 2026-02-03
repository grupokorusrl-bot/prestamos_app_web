import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { DollarSign, Calendar, AlertTriangle, CheckCircle, Phone } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Badge from '@/components/ui/Badge'
import Button from '@/components/ui/Button'
import PageTransition from '@/components/ui/PageTransition'
import { paymentsApi } from '@/lib/api'
import { formatCurrency, formatDate, formatPhone } from '@/lib/utils'
import { useToast } from '@/components/ui/Toast'

export default function Payments() {
  const navigate = useNavigate()
  const toast = useToast()
  const [todayPayments, setTodayPayments] = useState(null)
  const [dueToday, setDueToday] = useState(null)
  const [overdue, setOverdue] = useState(null)
  const [loading, setLoading] = useState(true)
  const [payingId, setPayingId] = useState(null)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const [todayRes, dueRes, overdueRes] = await Promise.all([
        paymentsApi.getToday(),
        paymentsApi.getDueToday(),
        paymentsApi.getOverdue()
      ])
      setTodayPayments(todayRes.data)
      setDueToday(dueRes.data)
      setOverdue(overdueRes.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const handleQuickPay = async (cuota, index, type) => {
    const uniqueId = `${type}-${index}`
    setPayingId(uniqueId)
    try {
      await paymentsApi.register({
        loan_id: cuota.loan_id,
        monto: cuota.monto,
        metodo: 'efectivo'
      })
      toast.success('Pago registrado', `${formatCurrency(cuota.monto)} cobrado a ${cuota.cliente_nombre}`)
      fetchData()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'Error al registrar pago')
    } finally {
      setPayingId(null)
    }
  }

  if (loading) return (
    <div className="space-y-4">
      {[...Array(3)].map((_, i) => (
        <div key={i} className="h-32 bg-bg-secondary rounded-xl animate-pulse" />
      ))}
    </div>
  )

  return (
    <PageTransition>
      <div className="space-y-6">
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Pagos</h2>
          <p className="text-text-secondary mt-1">Gestiona cobros y cuotas pendientes</p>
        </motion.div>

        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <Card className="h-full">
              <CardContent className="pt-6">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-success/10">
                    <DollarSign className="w-6 h-6 text-success" />
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Recaudado Hoy</p>
                    <p className="text-2xl font-bold text-text-primary">
                      {formatCurrency(todayPayments?.total_recaudado || 0)}
                    </p>
                    <p className="text-xs text-text-muted">{todayPayments?.cantidad || 0} pagos</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
          >
            <Card className="h-full">
              <CardContent className="pt-6">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-warning/10">
                    <Calendar className="w-6 h-6 text-warning" />
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Vencen Hoy</p>
                    <p className="text-2xl font-bold text-text-primary">{dueToday?.cantidad || 0}</p>
                    <p className="text-xs text-text-muted">
                      {formatCurrency(dueToday?.cuotas?.reduce((sum, c) => sum + c.monto, 0) || 0)}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <Card className="h-full border-danger/30 bg-danger/[0.02]">
              <CardContent className="pt-6">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-danger/10">
                    <AlertTriangle className="w-6 h-6 text-danger" />
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Cuotas Vencidas</p>
                    <p className="text-2xl font-bold text-danger">{overdue?.total_vencidas || 0}</p>
                    <p className="text-xs text-text-muted">
                      {formatCurrency(overdue?.monto_total || 0)} pendiente
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Due Today */}
        <Card delay={0.2}>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="w-5 h-5 text-warning" />
              Cobrar Hoy ({dueToday?.cantidad || 0})
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            {dueToday?.cuotas?.length === 0 ? (
              <div className="p-10 text-center">
                <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-success/10 flex items-center justify-center">
                  <CheckCircle className="w-8 h-8 text-success" />
                </div>
                <p className="font-medium text-text-primary">Todo al dia</p>
                <p className="text-sm text-text-secondary mt-1">No hay cuotas pendientes para hoy</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border bg-bg-secondary/30">
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Cliente</th>
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Prestamo</th>
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Cuota</th>
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Monto</th>
                      <th className="text-right p-4 text-xs text-text-secondary uppercase font-semibold">Accion</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dueToday?.cuotas?.map((c, i) => (
                      <motion.tr
                        key={i}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.03 }}
                        className="border-b border-border/50 hover:bg-bg-hover/50 transition-colors"
                      >
                        <td className="p-4">
                          <button
                            onClick={() => navigate(`/loans/${c.loan_id}`)}
                            className="font-semibold text-text-primary hover:text-info transition-colors"
                          >
                            {c.cliente_nombre}
                          </button>
                          {c.telefono && (
                            <p className="text-sm text-text-muted flex items-center gap-1 mt-0.5">
                              <Phone className="w-3 h-3" />
                              {formatPhone(c.telefono)}
                            </p>
                          )}
                        </td>
                        <td className="p-4 text-info font-medium">#{c.loan_id}</td>
                        <td className="p-4">#{c.cuota}</td>
                        <td className="p-4 font-bold text-text-primary">{formatCurrency(c.monto)}</td>
                        <td className="p-4 text-right">
                          <Button
                            size="sm"
                            onClick={(e) => {
                              e.stopPropagation()
                              handleQuickPay(c, i, 'due')
                            }}
                            isLoading={payingId === `due-${i}`}
                          >
                            <DollarSign className="w-4 h-4" />
                            Cobrar
                          </Button>
                        </td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Overdue */}
        <Card delay={0.3} className={overdue?.total_vencidas > 0 ? 'border-danger/30' : ''}>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-danger">
              <AlertTriangle className="w-5 h-5" />
              Cuotas Vencidas ({overdue?.total_vencidas || 0})
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            {overdue?.cuotas?.length === 0 ? (
              <div className="p-10 text-center">
                <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-success/10 flex items-center justify-center">
                  <CheckCircle className="w-8 h-8 text-success" />
                </div>
                <p className="font-medium text-text-primary">Excelente</p>
                <p className="text-sm text-text-secondary mt-1">No hay cuotas vencidas</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border bg-bg-secondary/30">
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Cliente</th>
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Vencimiento</th>
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Atraso</th>
                      <th className="text-left p-4 text-xs text-text-secondary uppercase font-semibold">Monto</th>
                      <th className="text-right p-4 text-xs text-text-secondary uppercase font-semibold">Accion</th>
                    </tr>
                  </thead>
                  <tbody>
                    {overdue?.cuotas?.slice(0, 20).map((c, i) => (
                      <motion.tr
                        key={i}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.03 }}
                        className="border-b border-border/50 hover:bg-bg-hover/50 transition-colors"
                      >
                        <td className="p-4">
                          <button
                            onClick={() => navigate(`/loans/${c.loan_id}`)}
                            className="font-semibold text-text-primary hover:text-info transition-colors"
                          >
                            {c.cliente_nombre}
                          </button>
                          {c.telefono && (
                            <p className="text-sm text-text-muted flex items-center gap-1 mt-0.5">
                              <Phone className="w-3 h-3" />
                              {formatPhone(c.telefono)}
                            </p>
                          )}
                        </td>
                        <td className="p-4 text-text-secondary">{formatDate(c.fecha_vencimiento)}</td>
                        <td className="p-4">
                          <Badge variant="danger">{c.dias_atraso}d</Badge>
                        </td>
                        <td className="p-4">
                          <span className="font-bold text-text-primary">{formatCurrency(c.monto)}</span>
                          {c.mora > 0 && (
                            <span className="text-danger text-sm ml-2">+{formatCurrency(c.mora)}</span>
                          )}
                        </td>
                        <td className="p-4 text-right">
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={(e) => {
                              e.stopPropagation()
                              handleQuickPay(c, i, 'overdue')
                            }}
                            isLoading={payingId === `overdue-${i}`}
                          >
                            <DollarSign className="w-4 h-4" />
                            Cobrar
                          </Button>
                        </td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </PageTransition>
  )
}
