import { useEffect, useMemo, useState } from 'react'
import PageTransition from '@/components/ui/PageTransition'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { lotteryApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'
import { formatCurrency, formatDate } from '@/lib/utils'

const LOTTERY_OPTIONS = [
  'Loteria Nacional',
  'Leidsa',
  'Loteka',
  'New York AM',
  'New York PM',
  'Florida AM',
  'Florida PM',
  'Anguila',
  'La Primera',
  'Real',
  'Loto Pool'
]

const BET_TYPES = ['Quiniela', 'Pale', 'Tripleta', 'Super Pale', 'Loto']

const todayStr = () => new Date().toISOString().slice(0, 10)

export default function LotteryPOS() {
  const toast = useToast()
  const [sales, setSales] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [form, setForm] = useState({
    lottery_name: '',
    bet_type: 'Quiniela',
    numbers: '',
    amount: '',
    draw_date: todayStr()
  })

  const fetchSales = async (targetDate = form.draw_date) => {
    try {
      const res = await lotteryApi.list({ on_date: targetDate })
      setSales(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchSales()
  }, [])

  const totalAmount = useMemo(
    () => sales.reduce((sum, s) => sum + (s.status === 'void' ? 0 : (s.amount || 0)), 0),
    [sales]
  )

  const handleSubmit = async () => {
    if (!form.lottery_name || !form.numbers || !form.amount) {
      toast.error('Datos requeridos', 'Completa loteria, numeros y monto')
      return
    }
    setSubmitting(true)
    try {
      await lotteryApi.create({
        lottery_name: form.lottery_name,
        bet_type: form.bet_type,
        numbers: form.numbers,
        amount: Number(form.amount),
        draw_date: form.draw_date
      })
      toast.success('Venta registrada', 'Ticket guardado')
      setForm({ ...form, numbers: '', amount: '' })
      fetchSales()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo registrar')
    } finally {
      setSubmitting(false)
    }
  }

  const voidSale = async (id) => {
    const reason = window.prompt('Motivo de anulación:')
    if (!reason) return
    try {
      await lotteryApi.void(id, { reason })
      toast.success('Anulada', 'Venta anulada')
      fetchSales()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo anular')
    }
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">POS Loteria</h2>
          <p className="text-text-secondary mt-1">Registro rapido de ventas de loteria.</p>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Nueva venta</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
              <input
                list="lotteryOptions"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                placeholder="Loteria"
                value={form.lottery_name}
                onChange={(e) => setForm({ ...form, lottery_name: e.target.value })}
              />
              <datalist id="lotteryOptions">
                {LOTTERY_OPTIONS.map((l) => (
                  <option key={l} value={l} />
                ))}
              </datalist>
              <select
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.bet_type}
                onChange={(e) => setForm({ ...form, bet_type: e.target.value })}
              >
                {BET_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
              <input
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                placeholder="Numeros"
                value={form.numbers}
                onChange={(e) => setForm({ ...form, numbers: e.target.value })}
              />
              <input
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                placeholder="Monto RD$"
                value={form.amount}
                onChange={(e) => setForm({ ...form, amount: e.target.value })}
              />
              <input
                type="date"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.draw_date}
                onChange={(e) => {
                  const nextDate = e.target.value
                  setForm({ ...form, draw_date: nextDate })
                  fetchSales(nextDate)
                }}
              />
            </div>
            <div className="mt-4">
              <Button onClick={handleSubmit} isLoading={submitting}>
                Registrar venta
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Ventas del dia</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm text-text-secondary">Total:</p>
              <p className="text-lg font-bold text-text-primary">{formatCurrency(totalAmount)}</p>
            </div>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : sales.length === 0 ? (
              <div className="text-sm text-text-secondary">No hay ventas.</div>
            ) : (
              <div className="space-y-3">
                {sales.map((s) => (
                  <div
                    key={s.id}
                    className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div>
                      <p className="font-semibold text-text-primary">{s.lottery_name}</p>
                      <p className="text-xs text-text-muted">
                        {s.bet_type} · {s.numbers} · {formatDate(s.draw_date)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-bold text-text-primary">{formatCurrency(s.amount || 0)}</p>
                      <Badge variant={s.status === 'void' ? 'danger' : 'success'}>
                        {s.status}
                      </Badge>
                      {s.status !== 'void' && (
                        <div className="mt-2">
                          <Button size="sm" variant="secondary" onClick={() => voidSale(s.id)}>
                            Anular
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
