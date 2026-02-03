import { useEffect, useState } from 'react'
import PageTransition from '@/components/ui/PageTransition'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { loanRequestsApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'
import useAuthStore from '@/store/authStore'
import { formatDate } from '@/lib/utils'

export default function LoanRequests() {
  const toast = useToast()
  const user = useAuthStore((state) => state.user)
  const canManageLink = ['admin', 'super_admin', 'supervisor'].includes(user?.role)

  const [link, setLink] = useState(null)
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchRequests()
    if (canManageLink) {
      fetchLink()
    }
  }, [])

  const fetchLink = async () => {
    try {
      const res = await loanRequestsApi.getLink()
      setLink(res.data)
    } catch (e) {
      console.error(e)
    }
  }

  const rotateLink = async () => {
    try {
      const res = await loanRequestsApi.createLink({ rotate: true })
      setLink(res.data)
      toast.success('Link actualizado', 'Se genero un nuevo enlace')
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo generar link')
    }
  }

  const fetchRequests = async () => {
    try {
      const res = await loanRequestsApi.list()
      setRequests(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const updateStatus = async (id, status) => {
    try {
      await loanRequestsApi.updateStatus(id, { status })
      toast.success('Actualizado', 'Estado actualizado')
      fetchRequests()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo actualizar')
    }
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Solicitudes de Prestamo</h2>
          <p className="text-text-secondary mt-1">Comparte un enlace y recibe solicitudes.</p>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Link publico</CardTitle>
          </CardHeader>
          <CardContent>
            {canManageLink ? (
              <div className="space-y-3">
                <input
                  className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                  value={link?.url || 'Genera un enlace'}
                  readOnly
                />
                <Button variant="secondary" onClick={rotateLink}>
                  Generar nuevo enlace
                </Button>
              </div>
            ) : (
              <div className="text-sm text-text-secondary">No autorizado para crear link.</div>
            )}
          </CardContent>
        </Card>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Solicitudes recibidas</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : requests.length === 0 ? (
              <div className="text-sm text-text-secondary">No hay solicitudes.</div>
            ) : (
              <div className="space-y-3">
                {requests.map((r) => (
                  <div
                    key={r.id}
                    className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div>
                      <p className="font-semibold text-text-primary">{r.full_name}</p>
                      <p className="text-xs text-text-muted">
                        {r.phone || 'Sin telefono'} · {r.amount ? `RD$ ${r.amount}` : 'Monto no indicado'}
                      </p>
                      <p className="text-xs text-text-muted">
                        {r.created_at ? formatDate(r.created_at) : '—'}
                      </p>
                    </div>
                    <div className="text-right">
                      <Badge variant={r.status === 'approved' ? 'success' : r.status === 'rejected' ? 'danger' : 'warning'}>
                        {r.status}
                      </Badge>
                      <div className="mt-2 flex gap-2 justify-end">
                        <Button size="sm" onClick={() => updateStatus(r.id, 'approved')}>
                          Aprobar
                        </Button>
                        <Button size="sm" variant="secondary" onClick={() => updateStatus(r.id, 'rejected')}>
                          Rechazar
                        </Button>
                      </div>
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
