import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Calendar, DollarSign, AlertTriangle, CheckCircle, Phone, Check, ClipboardCheck, MapPin } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Badge from '@/components/ui/Badge'
import Button from '@/components/ui/Button'
import PageTransition from '@/components/ui/PageTransition'
import { paymentsApi, routesApi, batchesApi, expensesApi } from '@/lib/api'
import { formatCurrency, formatDate, formatPhone } from '@/lib/utils'
import { useToast } from '@/components/ui/Toast'
import useAuthStore from '@/store/authStore'

export default function RuteroToday() {
  const navigate = useNavigate()
  const toast = useToast()
  const user = useAuthStore((state) => state.user)
  const isCollector = user?.role === 'collector'

  const [todayPayments, setTodayPayments] = useState(null)
  const [dueToday, setDueToday] = useState(null)
  const [overdue, setOverdue] = useState(null)
  const [loading, setLoading] = useState(true)

  const [routeClients, setRouteClients] = useState([])
  const [routeLogs, setRouteLogs] = useState([])
  const [routeLoading, setRouteLoading] = useState(true)
  const [todayBatch, setTodayBatch] = useState(null)
  const [selectedClientId, setSelectedClientId] = useState(null)
  const [confirmReady, setConfirmReady] = useState(false)
  const [contactForms, setContactForms] = useState({})
  const [payingId, setPayingId] = useState(null)
  const [closing, setClosing] = useState(false)
  const [expenseForm, setExpenseForm] = useState({
    expense_type: 'desayuno',
    amount: '',
    note: ''
  })
  const [expenseReceipt, setExpenseReceipt] = useState(null)
  const [submittingExpense, setSubmittingExpense] = useState(false)
  const [myExpenses, setMyExpenses] = useState([])
  const [expensesLoading, setExpensesLoading] = useState(true)

  useEffect(() => {
    if (!isCollector) {
      navigate('/dashboard')
      return
    }
    fetchData()
    fetchRoute()
    fetchBatch()
    fetchExpenses()
  }, [])

  useEffect(() => {
    if (!selectedClientId) return
    setConfirmReady(false)
    const t = setTimeout(() => setConfirmReady(true), 1000)
    return () => clearTimeout(t)
  }, [selectedClientId])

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

  const fetchRoute = async () => {
    try {
      const [clientsRes, logsRes] = await Promise.all([
        routesApi.myClients(),
        routesApi.getTodayLogs()
      ])
      setRouteClients(clientsRes.data || [])
      setRouteLogs(logsRes.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setRouteLoading(false)
    }
  }

  const fetchBatch = async () => {
    try {
      const res = await batchesApi.ruteroToday()
      setTodayBatch((res.data || [])[0] || null)
    } catch (e) {
      console.error(e)
    }
  }

  const logContact = async (clientId, outcome, note) => {
    try {
      await routesApi.logContact({
        client_id: clientId,
        outcome,
        note
      })
      toast.success('Contacto registrado', 'Se guardó el resultado del cliente')
      fetchRoute()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo registrar el contacto')
    }
  }

  const handleCloseRoute = async () => {
    setClosing(true)
    try {
      const res = await batchesApi.close({})
      toast.success('Ruta enviada', `Total: ${formatCurrency(res.data?.total || 0)}`)
      fetchRoute()
      fetchBatch()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo cerrar la ruta')
    } finally {
      setClosing(false)
    }
  }

  const handleQuickPay = async (cuota, id) => {
    setPayingId(id)
    try {
      const gps = await getCurrentLocation()
      let gpsNote = null
      const client = routeClients.find((c) => c.id === cuota.cliente_id)

      if (!gps) {
        gpsNote = window.prompt('GPS no disponible. Escribe una nota obligatoria:')
        if (!gpsNote) {
          toast.error('Nota requerida', 'Debes indicar por qué no hay GPS')
          return
        }
      } else if (!client?.gps_lat || !client?.gps_lng) {
        gpsNote = window.prompt('Cliente sin ubicación registrada. Escribe una nota obligatoria:')
        if (!gpsNote) {
          toast.error('Nota requerida', 'Debes indicar la razón')
          return
        }
      } else {
        const distance = calculateDistanceM(
          client.gps_lat,
          client.gps_lng,
          gps.lat,
          gps.lng
        )
        if (distance > 150) {
          gpsNote = window.prompt(`Pago fuera de GPS (${Math.round(distance)}m). Nota obligatoria:`)
          if (!gpsNote) {
            toast.error('Nota requerida', 'Debes indicar por qué cobraste fuera de GPS')
            return
          }
        }
      }

      await paymentsApi.register({
        loan_id: cuota.loan_id,
        monto: cuota.monto,
        metodo: 'efectivo',
        gps_lat: gps?.lat,
        gps_lng: gps?.lng,
        gps_accuracy: gps?.accuracy,
        gps_note: gpsNote || undefined,
        source: 'online'
      })
      if (cuota.cliente_id) {
        await logContact(cuota.cliente_id, 'paid', null)
      }
      toast.success('Pago registrado', `${formatCurrency(cuota.monto)} cobrado a ${cuota.cliente_nombre}`)
      fetchData()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'Error al registrar pago')
    } finally {
      setPayingId(null)
    }
  }

  const getCurrentLocation = () => new Promise((resolve) => {
    if (!navigator.geolocation) {
      resolve(null)
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        resolve({
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
          accuracy: pos.coords.accuracy
        })
      },
      () => resolve(null),
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    )
  })

  const calculateDistanceM = (lat1, lng1, lat2, lng2) => {
    const toRad = (v) => (v * Math.PI) / 180
    const r = 6371000
    const dLat = toRad(lat2 - lat1)
    const dLng = toRad(lng2 - lng1)
    const a = Math.sin(dLat / 2) ** 2 +
      Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) *
      Math.sin(dLng / 2) ** 2
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
    return r * c
  }

  const handleExpenseSubmit = async () => {
    if (!expenseForm.amount || Number(expenseForm.amount) <= 0) {
      toast.error('Monto requerido', 'Ingresa un monto válido')
      return
    }
    setSubmittingExpense(true)
    try {
      const createRes = await expensesApi.create({
        expense_type: expenseForm.expense_type,
        amount: Number(expenseForm.amount),
        note: expenseForm.note || undefined
      })
      const expenseId = createRes.data?.expense_id
      if (expenseReceipt && expenseId) {
        await expensesApi.uploadReceipt(expenseId, expenseReceipt)
      }
      toast.success('Gasto enviado', 'Pendiente de aprobación')
      setExpenseForm({ expense_type: 'desayuno', amount: '', note: '' })
      setExpenseReceipt(null)
      fetchExpenses()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo registrar gasto')
    } finally {
      setSubmittingExpense(false)
    }
  }

  const fetchExpenses = async () => {
    try {
      const res = await expensesApi.mine()
      setMyExpenses(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setExpensesLoading(false)
    }
  }

  if (loading) return (
    <div className="space-y-4">
      {[...Array(3)].map((_, i) => (
        <div key={i} className="h-32 bg-bg-secondary rounded-xl animate-pulse" />
      ))}
    </div>
  )

  const logsByClient = routeLogs.reduce((acc, log) => {
    acc[log.client_id] = log
    return acc
  }, {})

  const dueByClient = (() => {
    const map = {}
    dueToday?.cuotas?.forEach((c) => {
      map[c.cliente_id] = {
        loan_id: c.loan_id,
        amount: c.monto,
        label: 'Hoy'
      }
    })
    overdue?.cuotas?.forEach((c) => {
      map[c.cliente_id] = {
        loan_id: c.loan_id,
        amount: (c.monto || 0) + (c.mora || 0),
        label: 'Vencido'
      }
    })
    return map
  })()

  const contactedCount = routeLogs.length
  const totalAssigned = routeClients.length

  return (
    <PageTransition>
      <div className="space-y-6">
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col md:flex-row md:items-center md:justify-between gap-4"
        >
          <div>
            <h2 className="text-3xl font-bold text-text-primary tracking-tight">Ruta de Hoy</h2>
            <p className="text-text-secondary mt-1">Cobros rápidos, contactos y cierre con control</p>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="info" className="gap-2 px-3 py-1">
              <ClipboardCheck className="w-3 h-3" />
              {contactedCount}/{totalAssigned} contactos
            </Badge>
            <Badge variant="secondary" className="gap-2 px-3 py-1">
              <MapPin className="w-3 h-3" />
              {todayBatch?.route_name || 'Ruta sin asignar'}
            </Badge>
            <Badge variant="warning" className="gap-2 px-3 py-1">
              <MapPin className="w-3 h-3" />
              GPS activo
            </Badge>
          </div>
        </motion.div>

        {/* Summary */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card>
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
          <Card>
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
          <Card className="border-danger/30 bg-danger/[0.02]">
            <CardContent className="pt-6">
              <div className="flex items-center gap-4">
                <div className="p-3 rounded-xl bg-danger/10">
                  <AlertTriangle className="w-6 h-6 text-danger" />
                </div>
                <div>
                  <p className="text-sm text-text-secondary">Vencidas</p>
                  <p className="text-2xl font-bold text-danger">{overdue?.total_vencidas || 0}</p>
                  <p className="text-xs text-text-muted">
                    {formatCurrency(overdue?.monto_total || 0)} pendiente
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Route */}
        <Card className="card-premium">
          <CardHeader className="flex items-center justify-between gap-4">
            <div>
              <CardTitle className="flex items-center gap-2">
                Clientes asignados
                <Badge variant="info">{contactedCount}/{totalAssigned}</Badge>
              </CardTitle>
              <p className="text-sm text-text-secondary mt-1">
                Registra contacto o cobra con 2 toques.
              </p>
            </div>
            <Button
              onClick={handleCloseRoute}
              isLoading={closing}
              disabled={routeLoading || contactedCount < totalAssigned}
            >
              Cerrar Ruta
            </Button>
          </CardHeader>
          <CardContent className="p-0">
            {routeLoading ? (
              <div className="p-6 text-sm text-text-secondary">Cargando ruta...</div>
            ) : routeClients.length === 0 ? (
              <div className="p-6 text-sm text-text-secondary">No tienes clientes asignados.</div>
            ) : (
              <div className="divide-y divide-border">
                {routeClients.map((client) => {
                  const log = logsByClient[client.id]
                  const due = dueByClient[client.id]
                  const isSelected = selectedClientId === client.id
                  const form = contactForms[client.id] || { outcome: 'no_responde', note: '' }

                  return (
                    <div
                      key={client.id}
                      className={`p-4 transition-colors ${isSelected ? 'bg-bg-hover/60' : 'hover:bg-bg-hover/40'}`}
                    >
                      <button
                        onClick={() => setSelectedClientId(client.id)}
                        className="w-full text-left"
                      >
                        <div className="flex items-center justify-between gap-4">
                          <div>
                            <p className="font-semibold text-text-primary">{client.nombre}</p>
                            <p className="text-xs text-text-muted">{client.direccion}</p>
                            {client.telefono && (
                              <p className="text-xs text-text-muted flex items-center gap-1 mt-1">
                                <Phone className="w-3 h-3" />
                                {formatPhone(client.telefono)}
                              </p>
                            )}
                          </div>
                          <div className="text-right">
                            {due ? (
                              <div>
                                <p className="text-xs text-text-muted">{due.label}</p>
                                <p className="font-bold text-text-primary">{formatCurrency(due.amount)}</p>
                              </div>
                            ) : (
                              <p className="text-xs text-text-muted">Sin pago hoy</p>
                            )}
                            {log && (
                              <Badge variant="success" className="mt-2">
                                {log.outcome}
                              </Badge>
                            )}
                          </div>
                        </div>
                      </button>

                      {isSelected && (
                        <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-3">
                          {due && (
                            <div className="md:col-span-1">
                              <Button
                                className="w-full"
                                disabled={!confirmReady}
                                onClick={() => handleQuickPay({
                                  loan_id: due.loan_id,
                                  monto: due.amount,
                                  cliente_nombre: client.nombre,
                                  cliente_id: client.id
                                }, client.id)}
                                isLoading={payingId === client.id}
                              >
                                {confirmReady ? (
                                  <>
                                    <DollarSign className="w-4 h-4" />
                                    Cobrar {formatCurrency(due.amount)}
                                  </>
                                ) : (
                                  <>
                                    <Check className="w-4 h-4" />
                                    Confirmar...
                                  </>
                                )}
                              </Button>
                            </div>
                          )}
                          <div className="md:col-span-2 space-y-2">
                            <div className="flex flex-col md:flex-row gap-2">
                              <select
                                className="flex-1 rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                                value={form.outcome}
                                onChange={(e) => setContactForms({
                                  ...contactForms,
                                  [client.id]: { ...form, outcome: e.target.value }
                                })}
                              >
                                <option value="paid">Pagó</option>
                                <option value="no_responde">No responde</option>
                                <option value="numero_incorrecto">Número incorrecto</option>
                                <option value="visitado_no_pago">Visitado sin pago</option>
                                <option value="otro">Otro</option>
                              </select>
                              <Button
                                variant="secondary"
                                onClick={() => {
                                  if (form.outcome !== 'paid' && !form.note) {
                                    toast.error('Nota requerida', 'Agrega una nota para cerrar este cliente')
                                    return
                                  }
                                  logContact(client.id, form.outcome, form.note)
                                }}
                              >
                                Registrar contacto
                              </Button>
                            </div>
                            <input
                              className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                              placeholder="Nota (obligatoria si no pagó)"
                              value={form.note}
                              onChange={(e) => setContactForms({
                                ...contactForms,
                                [client.id]: { ...form, note: e.target.value }
                              })}
                            />
                          </div>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Expenses */}
        <Card delay={0.2} className="card-premium">
          <CardHeader>
            <CardTitle>Registrar Gasto</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              <select
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={expenseForm.expense_type}
                onChange={(e) => setExpenseForm({ ...expenseForm, expense_type: e.target.value })}
              >
                <option value="desayuno">Desayuno</option>
                <option value="almuerzo">Almuerzo</option>
                <option value="cena">Cena</option>
                <option value="gasolina">Gasolina</option>
                <option value="avance_emergencia">Avance emergencia</option>
              </select>
              <input
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                placeholder="Monto (RD$)"
                value={expenseForm.amount}
                onChange={(e) => setExpenseForm({ ...expenseForm, amount: e.target.value })}
              />
              <input
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary md:col-span-2"
                placeholder="Nota (opcional)"
                value={expenseForm.note}
                onChange={(e) => setExpenseForm({ ...expenseForm, note: e.target.value })}
              />
            </div>
            <div className="mt-3">
              <label className="block text-xs font-semibold text-text-muted mb-2">Recibo (foto)</label>
              <input
                type="file"
                accept="image/*"
                onChange={(e) => setExpenseReceipt(e.target.files?.[0] || null)}
                className="block w-full text-sm text-text-secondary file:mr-3 file:rounded-lg file:border-0 file:bg-bg-secondary file:px-3 file:py-2 file:text-text-primary"
              />
            </div>
            <div className="mt-4">
              <Button onClick={handleExpenseSubmit} isLoading={submittingExpense}>
                Registrar gasto
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card delay={0.3} className="card-premium">
          <CardHeader>
            <CardTitle>Mis gastos</CardTitle>
          </CardHeader>
          <CardContent>
            {expensesLoading ? (
              <div className="text-sm text-text-secondary">Cargando gastos...</div>
            ) : myExpenses.length === 0 ? (
              <div className="text-sm text-text-secondary">No tienes gastos registrados.</div>
            ) : (
              <div className="space-y-3">
                {myExpenses.map((e) => (
                  <div
                    key={e.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div>
                      <p className="font-semibold text-text-primary">{e.type}</p>
                      <p className="text-xs text-text-muted">
                        {e.created_at ? formatDate(e.created_at) : '—'}
                      </p>
                      {e.receipt_view_url && (
                        <a
                          href={e.receipt_view_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-xs text-info underline mt-1 inline-block"
                        >
                          Ver recibo
                        </a>
                      )}
                    </div>
                    <div className="text-right">
                      <p className="font-bold text-text-primary">{formatCurrency(e.amount)}</p>
                      <Badge variant={e.status === 'approved' ? 'success' : e.status === 'rejected' ? 'danger' : 'warning'}>
                        {e.status}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </PageTransition>
  )
}
