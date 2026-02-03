import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Calendar, DollarSign, AlertTriangle, CheckCircle, Clock } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { loansApi, paymentsApi } from '@/lib/api'
import { formatCurrency, formatDate, getStatusColor } from '@/lib/utils'

export default function LoanDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [paymentAmount, setPaymentAmount] = useState('')
  const [paying, setPaying] = useState(false)

  useEffect(() => { fetchLoan() }, [id])

  const fetchLoan = async () => {
    try {
      const { data } = await loansApi.getOne(id)
      setData(data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const handlePayment = async () => {
    if (!paymentAmount) return
    setPaying(true)
    try {
      await paymentsApi.register({
        loan_id: parseInt(id),
        monto: parseFloat(paymentAmount),
        metodo: 'efectivo'
      })
      setPaymentAmount('')
      fetchLoan()
    } catch (e) {
      alert(e.response?.data?.detail || 'Error')
    } finally {
      setPaying(false)
    }
  }

  const applyMora = async () => {
    try {
      await loansApi.applyMora(id)
      fetchLoan()
    } catch (e) {}
  }

  if (loading) return <div className="animate-pulse h-96 bg-bg-secondary rounded-xl" />
  if (!data) return <div className="text-center py-12 text-text-secondary">Préstamo no encontrado</div>

  const { loan, cliente, resumen, schedule } = data

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/loans')}><ArrowLeft className="w-4 h-4" /></Button>
        <div className="flex-1">
          <h2 className="text-2xl font-bold text-text-primary">Préstamo #{loan.id}</h2>
          <p className="text-text-secondary">{cliente?.nombre}</p>
        </div>
        <Badge variant={getStatusColor(loan.estado)} className="text-base px-4 py-1">
          {loan.estado.toUpperCase()}
        </Badge>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Summary */}
        <Card className="lg:col-span-2">
          <CardHeader><CardTitle>Resumen</CardTitle></CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-sm text-text-secondary">Capital</p>
                <p className="text-xl font-bold text-text-primary">{formatCurrency(loan.monto)}</p>
              </div>
              <div>
                <p className="text-sm text-text-secondary">Total a Pagar</p>
                <p className="text-xl font-bold text-text-primary">{formatCurrency(loan.total_pagar)}</p>
              </div>
              <div>
                <p className="text-sm text-text-secondary">Cuota</p>
                <p className="text-xl font-bold text-text-primary">{formatCurrency(loan.cuota)}</p>
              </div>
              <div>
                <p className="text-sm text-text-secondary">Frecuencia</p>
                <p className="text-xl font-bold text-text-primary capitalize">{loan.frecuencia}</p>
              </div>
            </div>

            <div className="mt-6 p-4 bg-bg-secondary rounded-xl">
              <div className="flex justify-between mb-2">
                <span className="text-text-secondary">Progreso</span>
                <span className="text-text-primary font-medium">{resumen.cuotas_pagadas}/{resumen.total_cuotas}</span>
              </div>
              <div className="h-3 bg-bg-primary rounded-full overflow-hidden">
                <div className="h-full bg-success" style={{ width: `${(resumen.cuotas_pagadas / resumen.total_cuotas) * 100}%` }} />
              </div>
            </div>

            {resumen.mora_total > 0 && (
              <div className="mt-4 p-4 bg-danger/10 border border-danger/20 rounded-xl">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-danger">
                    <AlertTriangle className="w-5 h-5" />
                    <span className="font-medium">Mora Pendiente</span>
                  </div>
                  <span className="text-xl font-bold text-danger">{formatCurrency(resumen.mora_total)}</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Payment */}
        <Card>
          <CardHeader><CardTitle>Registrar Pago</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm text-text-secondary mb-1">Deuda Total</p>
              <p className="text-2xl font-bold text-text-primary">{formatCurrency(resumen.deuda_total)}</p>
            </div>
            <input
              type="number"
              placeholder="Monto a pagar"
              className="input"
              value={paymentAmount}
              onChange={(e) => setPaymentAmount(e.target.value)}
            />
            <Button className="w-full" onClick={handlePayment} isLoading={paying} disabled={!paymentAmount}>
              <DollarSign className="w-4 h-4" />
              Registrar Pago
            </Button>
            {resumen.cuotas_vencidas > 0 && (
              <Button variant="danger" className="w-full" onClick={applyMora}>
                Aplicar Mora
              </Button>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Schedule */}
      <Card>
        <CardHeader><CardTitle>Calendario de Pagos</CardTitle></CardHeader>
        <CardContent className="p-0">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border">
                <th className="text-left p-4 text-xs text-text-secondary uppercase">#</th>
                <th className="text-left p-4 text-xs text-text-secondary uppercase">Vencimiento</th>
                <th className="text-left p-4 text-xs text-text-secondary uppercase">Monto</th>
                <th className="text-left p-4 text-xs text-text-secondary uppercase">Mora</th>
                <th className="text-left p-4 text-xs text-text-secondary uppercase">Estado</th>
              </tr>
            </thead>
            <tbody>
              {schedule.map(s => (
                <tr key={s.numero_cuota} className="border-b border-border">
                  <td className="p-4">{s.numero_cuota}</td>
                  <td className="p-4">{formatDate(s.fecha_vencimiento)}</td>
                  <td className="p-4">{formatCurrency(s.monto)}</td>
                  <td className="p-4">{s.mora > 0 ? formatCurrency(s.mora) : '-'}</td>
                  <td className="p-4">
                    {s.pagado ? (
                      <Badge variant="success"><CheckCircle className="w-3 h-3 mr-1" />Pagado</Badge>
                    ) : new Date(s.fecha_vencimiento) < new Date() ? (
                      <Badge variant="danger"><AlertTriangle className="w-3 h-3 mr-1" />Vencido</Badge>
                    ) : (
                      <Badge variant="default"><Clock className="w-3 h-3 mr-1" />Pendiente</Badge>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  )
}
