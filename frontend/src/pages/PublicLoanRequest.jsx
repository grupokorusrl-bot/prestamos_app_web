import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { loanRequestsApi } from '@/lib/api'
import Button from '@/components/ui/Button'

export default function PublicLoanRequest() {
  const { token } = useParams()
  const [valid, setValid] = useState(null)
  const [loading, setLoading] = useState(true)
  const [submitted, setSubmitted] = useState(false)
  const [form, setForm] = useState({
    full_name: '',
    cedula: '',
    phone: '',
    amount: '',
    term: '',
    income: '',
    address: ''
  })

  useEffect(() => {
    const check = async () => {
      try {
        await loanRequestsApi.publicCheck(token)
        setValid(true)
      } catch (e) {
        setValid(false)
      } finally {
        setLoading(false)
      }
    }
    check()
  }, [token])

  const handleSubmit = async () => {
    if (!form.full_name || !form.phone) {
      alert('Nombre y telefono son requeridos')
      return
    }
    try {
      await loanRequestsApi.publicSubmit(token, {
        full_name: form.full_name,
        cedula: form.cedula || undefined,
        phone: form.phone,
        amount: form.amount ? Number(form.amount) : 0,
        term: form.term || undefined,
        income: form.income ? Number(form.income) : 0,
        address: form.address || undefined
      })
      setSubmitted(true)
    } catch (e) {
      alert('No se pudo enviar la solicitud')
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-bg-primary flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-info border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (!valid) {
    return (
      <div className="min-h-screen bg-bg-primary flex items-center justify-center">
        <div className="text-sm text-text-secondary">Link invalido</div>
      </div>
    )
  }

  if (submitted) {
    return (
      <div className="min-h-screen bg-bg-primary flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-text-primary">Solicitud enviada</h1>
          <p className="text-text-secondary mt-2">Nos pondremos en contacto contigo.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-bg-primary flex items-center justify-center p-6">
      <div className="w-full max-w-lg bg-white border border-border rounded-3xl p-8 shadow-premium">
        <h1 className="text-2xl font-bold text-text-primary">Solicitud de Prestamo</h1>
        <p className="text-text-secondary mt-1">Completa el formulario para solicitar.</p>

        <div className="space-y-3 mt-6">
          <input
            className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
            placeholder="Nombre completo"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
          <input
            className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
            placeholder="Cedula"
            value={form.cedula}
            onChange={(e) => setForm({ ...form, cedula: e.target.value })}
          />
          <input
            className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
            placeholder="Telefono"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
          <input
            className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
            placeholder="Monto solicitado"
            value={form.amount}
            onChange={(e) => setForm({ ...form, amount: e.target.value })}
          />
          <input
            className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
            placeholder="Plazo (ej. 30 dias)"
            value={form.term}
            onChange={(e) => setForm({ ...form, term: e.target.value })}
          />
          <input
            className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
            placeholder="Ingreso mensual"
            value={form.income}
            onChange={(e) => setForm({ ...form, income: e.target.value })}
          />
          <input
            className="w-full rounded-lg border border-border bg-bg-secondary px-3 py-2 text-sm text-text-primary"
            placeholder="Direccion"
            value={form.address}
            onChange={(e) => setForm({ ...form, address: e.target.value })}
          />
        </div>

        <div className="mt-6">
          <Button className="w-full" onClick={handleSubmit}>
            Enviar solicitud
          </Button>
        </div>
      </div>
    </div>
  )
}
