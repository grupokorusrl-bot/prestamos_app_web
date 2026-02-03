import { useEffect, useState } from 'react'
import { CheckCircle, XCircle, FileText } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import PageTransition from '@/components/ui/PageTransition'
import { expensesApi } from '@/lib/api'
import { formatCurrency } from '@/lib/utils'
import { useToast } from '@/components/ui/Toast'

export default function SupervisorExpenses() {
  const toast = useToast()
  const [pending, setPending] = useState([])
  const [loading, setLoading] = useState(true)
  const [actionId, setActionId] = useState(null)
  const [rejectNotes, setRejectNotes] = useState({})

  useEffect(() => {
    fetchPending()
  }, [])

  const fetchPending = async () => {
    try {
      const res = await expensesApi.pending()
      setPending(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const approve = async (id) => {
    setActionId(id)
    try {
      await expensesApi.approve(id)
      toast.success('Aprobado', 'El gasto fue aprobado')
      fetchPending()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo aprobar')
    } finally {
      setActionId(null)
    }
  }

  const reject = async (id) => {
    const note = rejectNotes[id]
    if (!note) {
      toast.error('Nota requerida', 'Indica el motivo del rechazo')
      return
    }
    setActionId(id)
    try {
      await expensesApi.reject(id, { note })
      toast.success('Rechazado', 'El gasto fue rechazado')
      fetchPending()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo rechazar')
    } finally {
      setActionId(null)
    }
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Aprobación de Gastos</h2>
          <p className="text-text-secondary mt-1">Revisa evidencias y autoriza rápidamente</p>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Pendientes</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : pending.length === 0 ? (
              <div className="text-sm text-text-secondary">No hay gastos pendientes.</div>
            ) : (
              <div className="space-y-3">
                {pending.map((e) => (
                  <div
                    key={e.id}
                    className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div className="space-y-1">
                      <p className="font-semibold text-text-primary">
                        {e.type} <Badge variant="warning" className="ml-2">pendiente</Badge>
                      </p>
                      <p className="text-sm text-text-muted">
                        Rutero #{e.rutero_id} · {formatCurrency(e.amount)}
                      </p>
                      {e.note && <p className="text-xs text-text-muted">Nota: {e.note}</p>}
                      {e.receipt_view_url && (
                        <a
                          href={e.receipt_view_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-xs text-info underline inline-flex items-center gap-1"
                        >
                          <FileText className="w-3 h-3" />
                          Ver recibo
                        </a>
                      )}
                    </div>

                    <div className="flex flex-col md:items-end gap-2">
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          onClick={() => approve(e.id)}
                          isLoading={actionId === e.id}
                        >
                          <CheckCircle className="w-4 h-4" />
                          Aprobar
                        </Button>
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => reject(e.id)}
                          isLoading={actionId === e.id}
                        >
                          <XCircle className="w-4 h-4" />
                          Rechazar
                        </Button>
                      </div>
                      <input
                        className="w-full md:w-64 rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                        placeholder="Motivo rechazo"
                        value={rejectNotes[e.id] || ''}
                        onChange={(evt) => setRejectNotes({ ...rejectNotes, [e.id]: evt.target.value })}
                      />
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
