import { useEffect, useState } from 'react'
import { MapPin, CheckCircle, AlertTriangle, Wallet } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import PageTransition from '@/components/ui/PageTransition'
import { batchesApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'
import useAuthStore from '@/store/authStore'

export default function DriverHandoff() {
  const toast = useToast()
  const user = useAuthStore((state) => state.user)
  const isDriver = user?.role === 'driver'

  const [batches, setBatches] = useState([])
  const [loading, setLoading] = useState(true)
  const [confirming, setConfirming] = useState(null)

  useEffect(() => {
    if (!isDriver) return
    fetchBatches()
  }, [])

  const fetchBatches = async () => {
    try {
      const res = await batchesApi.driverToday()
      setBatches(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const confirmHandoff = async (batchId) => {
    setConfirming(batchId)
    try {
      const gps = await getCurrentLocation()
      if (!gps) {
        toast.error('GPS requerido', 'Activa la ubicación para confirmar')
        return
      }
      await batchesApi.confirmHandoff(batchId, { lat: gps.lat, lng: gps.lng })
      toast.success('Confirmado', 'Handoff confirmado')
      fetchBatches()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo confirmar')
    } finally {
      setConfirming(null)
    }
  }

  if (!isDriver) {
    return (
      <div className="text-sm text-text-secondary">No autorizado</div>
    )
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Entrega de Efectivo</h2>
          <p className="text-text-secondary mt-1">Confirma el handoff con GPS y mantén el control</p>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Rutas asignadas hoy</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : batches.length === 0 ? (
              <div className="text-sm text-text-secondary">No tienes rutas asignadas.</div>
            ) : (
              <div className="space-y-3">
                {batches.map((b) => (
                  <div
                    key={b.id}
                    className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div>
                      <p className="font-semibold text-text-primary flex items-center gap-2">
                        <Wallet className="w-4 h-4 text-info" />
                        Batch #{b.id}
                      </p>
                      <p className="text-xs text-text-muted">
                        Rutero #{b.rutero_id} · {b.total_payments || 0} pagos
                      </p>
                      <p className="text-xs text-text-muted">
                        Ruta: {b.route_name || 'Sin ruta asignada'}
                      </p>
                      <p className="text-xs text-text-muted">
                        Total: RD${(b.total_collected || 0).toLocaleString()}
                      </p>
                    </div>
                    <div className="text-right">
                      <Badge variant={b.handoff_status === 'confirmed' ? 'success' : b.handoff_status === 'blocked' ? 'danger' : 'warning'}>
                        {b.handoff_status}
                      </Badge>
                      <div className="mt-2">
                        <Button
                          size="sm"
                          onClick={() => confirmHandoff(b.id)}
                          isLoading={confirming === b.id}
                          disabled={b.handoff_status === 'confirmed'}
                        >
                          <MapPin className="w-4 h-4" />
                          Confirmar GPS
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
