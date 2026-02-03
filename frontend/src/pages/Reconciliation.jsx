import { useEffect, useState } from 'react'
import PageTransition from '@/components/ui/PageTransition'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { reconciliationApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'
import { formatCurrency, formatDate } from '@/lib/utils'

export default function Reconciliation() {
  const toast = useToast()
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [form, setForm] = useState({
    period_start: '',
    period_end: '',
    expected_total: '',
    actual_total: '',
    expected_cash: '',
    actual_cash: '',
    expected_bank: '',
    actual_bank: '',
    note: ''
  })

  useEffect(() => {
    fetchRecords()
  }, [])

  const fetchRecords = async () => {
    try {
      const res = await reconciliationApi.list()
      setRecords(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async () => {
    if (!form.period_start || !form.period_end) {
      toast.error('Fechas requeridas', 'Selecciona el rango')
      return
    }
    setSubmitting(true)
    try {
      await reconciliationApi.create({
        period_start: form.period_start,
        period_end: form.period_end,
        expected_total: form.expected_total ? Number(form.expected_total) : 0,
        actual_total: form.actual_total ? Number(form.actual_total) : 0,
        expected_cash: form.expected_cash ? Number(form.expected_cash) : 0,
        actual_cash: form.actual_cash ? Number(form.actual_cash) : 0,
        expected_bank: form.expected_bank ? Number(form.expected_bank) : 0,
        actual_bank: form.actual_bank ? Number(form.actual_bank) : 0,
        note: form.note || undefined
      })
      toast.success('Conciliacion creada', 'Registro guardado')
      setForm({
        period_start: '',
        period_end: '',
        expected_total: '',
        actual_total: '',
        expected_cash: '',
        actual_cash: '',
        expected_bank: '',
        actual_bank: '',
        note: ''
      })
      fetchRecords()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo crear')
    } finally {
      setSubmitting(false)
    }
  }

  const closeRec = async (id) => {
    try {
      await reconciliationApi.close(id)
      toast.success('Cerrada', 'Conciliacion cerrada')
      fetchRecords()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo cerrar')
    }
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Conciliacion General</h2>
          <p className="text-text-secondary mt-1">Registro simple de cuadres contables.</p>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Nueva conciliacion</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              <input
                type="date"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.period_start}
                onChange={(e) => setForm({ ...form, period_start: e.target.value })}
              />
              <input
                type="date"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.period_end}
                onChange={(e) => setForm({ ...form, period_end: e.target.value })}
              />
              <input
                placeholder="Esperado total (RD$)"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.expected_total}
                onChange={(e) => setForm({ ...form, expected_total: e.target.value })}
              />
              <input
                placeholder="Contado total (RD$)"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.actual_total}
                onChange={(e) => setForm({ ...form, actual_total: e.target.value })}
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 mt-3">
              <input
                placeholder="Esperado efectivo"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.expected_cash}
                onChange={(e) => setForm({ ...form, expected_cash: e.target.value })}
              />
              <input
                placeholder="Contado efectivo"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.actual_cash}
                onChange={(e) => setForm({ ...form, actual_cash: e.target.value })}
              />
              <input
                placeholder="Esperado banco"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.expected_bank}
                onChange={(e) => setForm({ ...form, expected_bank: e.target.value })}
              />
              <input
                placeholder="Contado banco"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.actual_bank}
                onChange={(e) => setForm({ ...form, actual_bank: e.target.value })}
              />
            </div>

            <div className="mt-3">
              <input
                placeholder="Nota (opcional)"
                className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.note}
                onChange={(e) => setForm({ ...form, note: e.target.value })}
              />
            </div>

            <div className="mt-4">
              <Button onClick={handleSubmit} isLoading={submitting}>
                Guardar conciliacion
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Conciliaciones</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : records.length === 0 ? (
              <div className="text-sm text-text-secondary">No hay conciliaciones.</div>
            ) : (
              <div className="space-y-3">
                {records.map((r) => (
                  <div
                    key={r.id}
                    className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div>
                      <p className="font-semibold text-text-primary">
                        {formatDate(r.period_start)} - {formatDate(r.period_end)}
                      </p>
                      <p className="text-xs text-text-muted">
                        Esperado: {formatCurrency(r.expected_total || 0)} · Contado: {formatCurrency(r.actual_total || 0)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className={`font-bold ${r.variance_total === 0 ? 'text-success' : 'text-danger'}`}>
                        {formatCurrency(r.variance_total || 0)}
                      </p>
                      <Badge variant={r.status === 'closed' ? 'success' : 'warning'}>
                        {r.status}
                      </Badge>
                      {r.status !== 'closed' && (
                        <div className="mt-2">
                          <Button size="sm" onClick={() => closeRec(r.id)}>
                            Cerrar
                          </Button>
                        </div>
                      )}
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
