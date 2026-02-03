import { useEffect, useState } from 'react'
import { Phone, MessageCircle, AlertTriangle, BadgeCheck } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Badge from '@/components/ui/Badge'
import PageTransition from '@/components/ui/PageTransition'
import Button from '@/components/ui/Button'
import { receiptsApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'

export default function ReceiptDeliveries() {
  const toast = useToast()
  const [status, setStatus] = useState('failed')
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchItems()
  }, [status])

  const fetchItems = async () => {
    setLoading(true)
    try {
      const res = await receiptsApi.deliveries({ status })
      setItems(res.data || [])
    } catch (e) {
      toast.error('Error', 'No se pudieron cargar entregas')
    } finally {
      setLoading(false)
    }
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Entregas de Recibo</h2>
          <p className="text-text-secondary mt-1">Monitorea entregas fallidas y no confirmadas</p>
        </div>

        <div className="flex gap-2">
          <Button variant={status === 'failed' ? 'primary' : 'secondary'} onClick={() => setStatus('failed')}>
            Fallidas
          </Button>
          <Button variant={status === 'unconfirmed' ? 'primary' : 'secondary'} onClick={() => setStatus('unconfirmed')}>
            No confirmadas
          </Button>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Listado</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : items.length === 0 ? (
              <div className="text-sm text-text-secondary">No hay registros.</div>
            ) : (
              <div className="space-y-3">
                {items.map((d) => (
                  <div key={d.id} className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3">
                    <div>
                      <p className="font-semibold text-text-primary">
                        {d.client_name || 'Cliente'} · Recibo #{d.receipt_number || '—'}
                      </p>
                      <p className="text-xs text-text-muted flex items-center gap-2 mt-1">
                        <Phone className="w-3 h-3" />
                        {d.client_phone || 'Sin teléfono'}
                      </p>
                      {d.last_error && (
                        <p className="text-xs text-danger mt-1">{d.last_error}</p>
                      )}
                    </div>
                    <div className="text-right">
                      <Badge variant={status === 'failed' ? 'danger' : 'warning'}>{d.status}</Badge>
                      <p className="text-xs text-text-muted mt-1">{d.attempts || 0} intentos</p>
                      <p className="text-xs text-text-muted mt-1">Canal: {d.channel}</p>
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
