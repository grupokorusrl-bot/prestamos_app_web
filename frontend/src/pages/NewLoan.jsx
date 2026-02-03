import { useState, useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowLeft, Calculator, Calendar, DollarSign, Percent, CheckCircle } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import { loansApi, clientsApi } from '@/lib/api'
import { formatCurrency } from '@/lib/utils'

export default function NewLoan() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [loading, setLoading] = useState(false)
  const [clients, setClients] = useState([])
  const [selectedClient, setSelectedClient] = useState(null)
  const [calculation, setCalculation] = useState(null)
  const [error, setError] = useState(null)

  const [formData, setFormData] = useState({
    client_id: searchParams.get('client') || '',
    monto: '',
    frecuencia: 'diaria'
  })

  useEffect(() => {
    fetchClients()
  }, [])

  useEffect(() => {
    if (formData.client_id) {
      const client = clients.find(c => c.id === parseInt(formData.client_id))
      setSelectedClient(client)
    }
  }, [formData.client_id, clients])

  useEffect(() => {
    if (formData.monto && parseFloat(formData.monto) > 0) {
      calculateLoan()
    } else {
      setCalculation(null)
    }
  }, [formData.monto, formData.frecuencia])

  const fetchClients = async () => {
    try {
      const { data } = await clientsApi.getAll({ limit: 100 })
      setClients(data)
    } catch (e) {}
  }

  const calculateLoan = async () => {
    try {
      const { data } = await loansApi.calculate({
        monto: parseFloat(formData.monto),
        frecuencia: formData.frecuencia
      })
      setCalculation(data)
    } catch (e) {}
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      const { data } = await loansApi.create({
        client_id: parseInt(formData.client_id),
        monto: parseFloat(formData.monto),
        frecuencia: formData.frecuencia
      })
      navigate(`/loans/${data.loan_id}`)
    } catch (error) {
      setError(error.response?.data?.detail || 'Error al crear préstamo')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/loans')}><ArrowLeft className="w-4 h-4" /></Button>
        <div>
          <h2 className="text-2xl font-bold text-text-primary">Nuevo Préstamo</h2>
          <p className="text-text-secondary">Crea un nuevo préstamo para un cliente</p>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-danger/10 border border-danger/20 rounded-xl text-danger">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Client Selection */}
        <Card>
          <CardHeader><CardTitle>Seleccionar Cliente</CardTitle></CardHeader>
          <CardContent>
            <select
              className="input"
              value={formData.client_id}
              onChange={(e) => setFormData({ ...formData, client_id: e.target.value })}
              required
            >
              <option value="">Seleccione un cliente...</option>
              {clients.map(c => (
                <option key={c.id} value={c.id}>{c.nombre} {c.apellido} - {c.cedula}</option>
              ))}
            </select>

            {selectedClient && (
              <div className="mt-4 p-4 bg-bg-secondary rounded-xl">
                <p className="font-medium text-text-primary">{selectedClient.nombre} {selectedClient.apellido}</p>
                <p className="text-sm text-text-secondary">Score: {selectedClient.score_interno} · Riesgo: {selectedClient.nivel_riesgo}</p>
                {selectedClient.references?.length < 2 && (
                  <p className="text-sm text-danger mt-2">⚠️ Necesita mínimo 2 referencias</p>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Loan Details */}
        <Card>
          <CardHeader><CardTitle>Detalles del Préstamo</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <Input
              label="Monto (RD$)"
              type="number"
              placeholder="10000"
              icon={DollarSign}
              value={formData.monto}
              onChange={(e) => setFormData({ ...formData, monto: e.target.value })}
              required
            />

            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">Frecuencia de Pago</label>
              <div className="grid grid-cols-2 gap-4">
                {[
                  { value: 'diaria', label: 'Diaria', desc: '3% por 60 días' },
                  { value: 'semanal', label: 'Semanal', desc: '5% por 8 semanas' }
                ].map(opt => (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setFormData({ ...formData, frecuencia: opt.value })}
                    className={`p-4 rounded-xl border text-left transition-all ${
                      formData.frecuencia === opt.value
                        ? 'border-info bg-info/10'
                        : 'border-border hover:border-border-hover'
                    }`}
                  >
                    <p className="font-medium text-text-primary">{opt.label}</p>
                    <p className="text-sm text-text-secondary">{opt.desc}</p>
                  </button>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Calculation Preview */}
        {calculation && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
            <Card className="border-success/20 bg-success/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Calculator className="w-5 h-5" />
                  Resumen del Préstamo
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm text-text-secondary">Capital</p>
                    <p className="text-xl font-bold text-text-primary">{formatCurrency(calculation.monto)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Interés Total</p>
                    <p className="text-xl font-bold text-text-primary">{formatCurrency(calculation.interes_total)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Total a Pagar</p>
                    <p className="text-xl font-bold text-success">{formatCurrency(calculation.total_pagar)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Cuota {formData.frecuencia === 'diaria' ? 'Diaria' : 'Semanal'}</p>
                    <p className="text-xl font-bold text-text-primary">{formatCurrency(calculation.cuota)}</p>
                  </div>
                </div>
                <p className="mt-4 text-sm text-text-secondary">
                  {calculation.periodos} cuotas · Tasa: {calculation.tasa_porcentaje}
                </p>
              </CardContent>
            </Card>
          </motion.div>
        )}

        <div className="flex justify-end gap-3">
          <Button type="button" variant="secondary" onClick={() => navigate('/loans')}>Cancelar</Button>
          <Button type="submit" isLoading={loading} disabled={!calculation}>
            <CheckCircle className="w-4 h-4" />
            Crear Préstamo
          </Button>
        </div>
      </form>
    </div>
  )
}
