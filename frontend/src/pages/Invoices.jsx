import { useEffect, useState } from 'react'
import PageTransition from '@/components/ui/PageTransition'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { invoicesApi, clientsApi } from '@/lib/api'
import { useToast } from '@/components/ui/Toast'
import { formatCurrency, formatDate } from '@/lib/utils'

const emptyItem = { description: '', quantity: 1, unit_price: 0 }

export default function Invoices() {
  const toast = useToast()
  const [clients, setClients] = useState([])
  const [invoices, setInvoices] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [form, setForm] = useState({
    client_id: '',
    issued_date: '',
    due_date: '',
    tax: '',
    notes: ''
  })
  const [items, setItems] = useState([{ ...emptyItem }])

  useEffect(() => {
    fetchClients()
    fetchInvoices()
  }, [])

  const fetchClients = async () => {
    try {
      const res = await clientsApi.getAll()
      setClients(res.data || [])
    } catch (e) {
      console.error(e)
    }
  }

  const fetchInvoices = async () => {
    try {
      const res = await invoicesApi.list()
      setInvoices(res.data || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const handleAddItem = () => {
    setItems([...items, { ...emptyItem }])
  }

  const handleItemChange = (index, field, value) => {
    const next = [...items]
    next[index] = { ...next[index], [field]: value }
    setItems(next)
  }

  const handleSubmit = async () => {
    if (!items[0]?.description) {
      toast.error('Item requerido', 'Agrega al menos un item')
      return
    }
    setSubmitting(true)
    try {
      const payload = {
        client_id: form.client_id ? Number(form.client_id) : undefined,
        issued_date: form.issued_date || undefined,
        due_date: form.due_date || undefined,
        tax: form.tax ? Number(form.tax) : 0,
        notes: form.notes || undefined,
        items: items.map((i) => ({
          description: i.description,
          quantity: Number(i.quantity || 0),
          unit_price: Number(i.unit_price || 0)
        }))
      }
      await invoicesApi.create(payload)
      toast.success('Factura creada', 'Se registró la factura')
      setForm({ client_id: '', issued_date: '', due_date: '', tax: '', notes: '' })
      setItems([{ ...emptyItem }])
      fetchInvoices()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo crear factura')
    } finally {
      setSubmitting(false)
    }
  }

  const markPaid = async (id) => {
    try {
      await invoicesApi.markPaid(id)
      toast.success('Actualizado', 'Factura marcada como pagada')
      fetchInvoices()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo actualizar')
    }
  }

  const voidInvoice = async (id) => {
    const reason = window.prompt('Motivo de anulación:')
    if (!reason) return
    try {
      await invoicesApi.void(id, { reason })
      toast.success('Anulada', 'Factura anulada')
      fetchInvoices()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'No se pudo anular')
    }
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        <div>
          <h2 className="text-3xl font-bold text-text-primary tracking-tight">Facturacion</h2>
          <p className="text-text-secondary mt-1">Crea facturas simples para clientes.</p>
        </div>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Nueva Factura</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              <select
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.client_id}
                onChange={(e) => setForm({ ...form, client_id: e.target.value })}
              >
                <option value="">Cliente (opcional)</option>
                {clients.map((c) => (
                  <option key={c.id} value={c.id}>{c.nombre} {c.apellido}</option>
                ))}
              </select>
              <input
                type="date"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.issued_date}
                onChange={(e) => setForm({ ...form, issued_date: e.target.value })}
              />
              <input
                type="date"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.due_date}
                onChange={(e) => setForm({ ...form, due_date: e.target.value })}
              />
              <input
                placeholder="Impuesto (RD$)"
                className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                value={form.tax}
                onChange={(e) => setForm({ ...form, tax: e.target.value })}
              />
            </div>

            <div className="mt-4 space-y-3">
              {items.map((item, idx) => (
                <div key={idx} className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <input
                    placeholder="Descripcion"
                    className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary md:col-span-2"
                    value={item.description}
                    onChange={(e) => handleItemChange(idx, 'description', e.target.value)}
                  />
                  <input
                    placeholder="Cantidad"
                    className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                    value={item.quantity}
                    onChange={(e) => handleItemChange(idx, 'quantity', e.target.value)}
                  />
                  <input
                    placeholder="Precio"
                    className="rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                    value={item.unit_price}
                    onChange={(e) => handleItemChange(idx, 'unit_price', e.target.value)}
                  />
                </div>
              ))}
              <div>
                <Button variant="secondary" onClick={handleAddItem}>
                  Agregar item
                </Button>
              </div>
            </div>

            <div className="mt-4">
              <textarea
                placeholder="Notas (opcional)"
                className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
                rows="2"
                value={form.notes}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
              />
            </div>

            <div className="mt-4">
              <Button onClick={handleSubmit} isLoading={submitting}>
                Crear factura
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="card-premium">
          <CardHeader>
            <CardTitle>Facturas</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-sm text-text-secondary">Cargando...</div>
            ) : invoices.length === 0 ? (
              <div className="text-sm text-text-secondary">No hay facturas.</div>
            ) : (
              <div className="space-y-3">
                {invoices.map((inv) => (
                  <div
                    key={inv.id}
                    className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 rounded-xl border border-border px-4 py-3"
                  >
                    <div>
                      <p className="font-semibold text-text-primary">{inv.number}</p>
                      <p className="text-xs text-text-muted">
                        {inv.client_name || 'Sin cliente'} · {inv.issued_date ? formatDate(inv.issued_date) : '—'}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-bold text-text-primary">{formatCurrency(inv.total || 0)}</p>
                      <Badge variant={inv.status === 'paid' ? 'success' : inv.status === 'void' ? 'danger' : 'warning'}>
                        {inv.status}
                      </Badge>
                      <div className="mt-2 flex gap-2 justify-end">
                        {inv.status !== 'paid' && inv.status !== 'void' && (
                          <Button size="sm" onClick={() => markPaid(inv.id)}>
                            Marcar pagada
                          </Button>
                        )}
                        {inv.status !== 'void' && (
                          <Button size="sm" variant="secondary" onClick={() => voidInvoice(inv.id)}>
                            Anular
                          </Button>
                        )}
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
