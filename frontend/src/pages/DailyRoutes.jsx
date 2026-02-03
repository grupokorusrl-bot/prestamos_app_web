import { useEffect, useMemo, useState } from 'react'
import { MapPin, Users, Truck, Calendar } from 'lucide-react'
import PageTransition from '@/components/ui/PageTransition'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { batchesApi, organizationsApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'
import useAuthStore from '@/store/authStore'

const ROUTE_SUGGESTIONS = [
  'TERRENAS',
  'SAMANA',
  'SANCHEZ',
  'NAGUA',
  'BANI',
  'BONAO',
  'SANTIAGO'
]

const getTodayDate = () => new Date().toISOString().slice(0, 10)

export default function DailyRoutes() {
  const toast = useToast()
  const user = useAuthStore((state) => state.user)
  const canManage = ['supervisor', 'admin', 'super_admin'].includes(user?.role)

  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [batches, setBatches] = useState([])
  const [submitting, setSubmitting] = useState(false)
  const [form, setForm] = useState({
    batch_date: getTodayDate(),
    rutero_id: '',
    driver_id: '',
    route_name: ''
  })

  const ruteros = useMemo(
    () => users.filter((u) => u.role === 'collector'),
    [users]
  )
  const drivers = useMemo(
    () => users.filter((u) => u.role === 'driver'),
    [users]
  )

  useEffect(() => {
    if (!canManage) return
    fetchUsers()
    fetchBatches(getTodayDate())
  }, [])

  const fetchUsers = async () => {
    try {
      const res = await organizationsApi.getUsers()
      setUsers(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const fetchBatches = async (date) => {
    try {
      const res = await batchesApi.day({ on_date: date })
      setBatches(res.data || [])
    } catch (e) {
      console.error(e)
    }
  }

  const handleAssign = async () => {
    if (!form.rutero_id || !form.route_name.trim()) {
      toast.error('Datos requeridos', 'Selecciona rutero y ruta')
      return
    }
    setSubmitting(true)
    try {
      await batchesApi.assignRoute({
        rutero_id: Number(form.rutero_id),
        driver_id: form.driver_id ? Number(form.driver_id) : undefined,
        batch_date: form.batch_date,
        route_name: form.route_name.trim().toUpperCase()
      })
      toast.success('Ruta asignada', 'La ruta del dia fue guardada')
      fetchBatches(form.batch_date)
      setForm({
        ...form,
        route_name: ''
      })
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo asignar la ruta')
    } finally {
      setSubmitting(false)
    }
  }

  const nameById = useMemo(() => {
    const map = {}
    users.forEach((u) => {
      map[u.id] = u.full_name || u.username
    })
    return map
  }, [users])

  if (!canManage) {
    return <div className="text-sm text-text-secondary">No autorizado</div>
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Rutas del Dia</h2>
          <p className="text-text-secondary mt-1">
            Asigna barrio, rutero y driver para la ruta de hoy.
          </p>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Asignar Ruta</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              <div className="flex items-center gap-2 rounded-lg border border-border bg-bg-secondary px-3 py-2">
                <Calendar className="w-4 h-4 text-text-muted" />
                <input
                  type="date"
                  className="w-full bg-transparent text-sm text-text-primary outline-none"
                  value={form.batch_date}
                  onChange={(e) => {
                    setForm({ ...form, batch_date: e.target.value })
                    fetchBatches(e.target.value)
                  }}
                />
              </div>

              <div className="flex items-center gap-2 rounded-lg border border-border bg-bg-secondary px-3 py-2">
                <Users className="w-4 h-4 text-text-muted" />
                <select
                  className="w-full bg-transparent text-sm text-text-primary outline-none"
                  value={form.rutero_id}
                  onChange={(e) => setForm({ ...form, rutero_id: e.target.value })}
                >
                  <option value="">Selecciona rutero</option>
                  {ruteros.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.full_name || r.username}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-center gap-2 rounded-lg border border-border bg-bg-secondary px-3 py-2">
                <Truck className="w-4 h-4 text-text-muted" />
                <select
                  className="w-full bg-transparent text-sm text-text-primary outline-none"
                  value={form.driver_id}
                  onChange={(e) => setForm({ ...form, driver_id: e.target.value })}
                >
                  <option value="">Driver (opcional)</option>
                  {drivers.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.full_name || d.username}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-center gap-2 rounded-lg border border-border bg-bg-secondary px-3 py-2">
                <MapPin className="w-4 h-4 text-text-muted" />
                <input
                  list="routeSuggestions"
                  className="w-full bg-transparent text-sm text-text-primary outline-none"
                  placeholder="Barrio / ruta (ej. SAMANA)"
                  value={form.route_name}
                  onChange={(e) => setForm({ ...form, route_name: e.target.value })}
                />
                <datalist id="routeSuggestions">
                  {ROUTE_SUGGESTIONS.map((r) => (
                    <option key={r} value={r} />
                  ))}
                </datalist>
              </div>
            </div>

            <div className="mt-4">
              <Button onClick={handleAssign} isLoading={submitting}>
                Asignar ruta
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Rutas asignadas</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : batches.length === 0 ? (
              <div className="text-sm text-text-secondary">No hay rutas asignadas para esta fecha.</div>
            ) : (
              <div className="space-y-3">
                {batches.map((b) => (
                  <div
                    key={b.id}
                    className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div>
                      <p className="font-semibold text-text-primary">{b.route_name || 'Sin ruta'}</p>
                      <p className="text-xs text-text-muted">
                        Rutero: {nameById[b.rutero_id] || `#${b.rutero_id}`}
                      </p>
                      <p className="text-xs text-text-muted">
                        Driver: {b.driver_id ? (nameById[b.driver_id] || `#${b.driver_id}`) : '-'}
                      </p>
                    </div>
                    <div className="text-right">
                      <Badge variant={b.status === 'approved' ? 'success' : b.status === 'submitted' ? 'warning' : 'secondary'}>
                        {b.status}
                      </Badge>
                      <p className="text-xs text-text-muted mt-2">
                        RD${(b.total_collected || 0).toLocaleString()} · {b.total_payments || 0} pagos
                      </p>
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
