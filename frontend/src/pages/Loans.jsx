import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Wallet, Plus, AlertTriangle, DollarSign, X, Check, Loader2
} from 'lucide-react'
import { Card, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import PageTransition from '@/components/ui/PageTransition'
import { loansApi, paymentsApi } from '@/lib/api'
import { formatCurrency, formatDate, getStatusColor, getStatusLabel } from '@/lib/utils'
import { useToast } from '@/components/ui/Toast'

// Quick Pay Modal Component
function QuickPayModal({ loan, onClose, onSuccess }) {
  const [amount, setAmount] = useState('')
  const [loading, setLoading] = useState(false)
  const toast = useToast()

  const suggestedAmounts = [
    { label: 'Cuota', value: loan.cuota },
    { label: 'Deuda total', value: loan.saldo_pendiente || loan.cuota * (loan.periodos - loan.cuotas_pagadas) }
  ]

  const handlePay = async () => {
    if (!amount || parseFloat(amount) <= 0) return

    setLoading(true)
    try {
      await paymentsApi.register({
        loan_id: loan.id,
        monto: parseFloat(amount),
        metodo: 'efectivo'
      })
      toast.success('Pago registrado', `Se registro un pago de ${formatCurrency(parseFloat(amount))}`)
      onSuccess()
      onClose()
    } catch (error) {
      toast.error('Error', error.response?.data?.detail || 'Error al registrar pago')
    } finally {
      setLoading(false)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <motion.div
        initial={{ scale: 0.95, opacity: 0, y: 20 }}
        animate={{ scale: 1, opacity: 1, y: 0 }}
        exit={{ scale: 0.95, opacity: 0, y: 20 }}
        transition={{ type: 'spring', stiffness: 400, damping: 30 }}
        className="bg-white rounded-3xl w-full max-w-md overflow-hidden shadow-premium"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="p-6 border-b border-border">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-xl font-bold text-text-primary">Pago Rapido</h3>
              <p className="text-sm text-text-secondary mt-0.5">Prestamo #{loan.id}</p>
            </div>
            <motion.button
              whileHover={{ scale: 1.1, rotate: 90 }}
              whileTap={{ scale: 0.9 }}
              onClick={onClose}
              className="p-2 hover:bg-bg-hover rounded-xl transition-colors"
            >
              <X className="w-5 h-5 text-text-muted" />
            </motion.button>
          </div>
        </div>

        <div className="p-6 space-y-5">
          {/* Quick Amount Buttons */}
          <div className="flex gap-3">
            {suggestedAmounts.map((s, index) => (
              <motion.button
                key={s.label}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setAmount(s.value.toString())}
                className={`flex-1 p-4 rounded-2xl border-2 text-center transition-all duration-200 ${
                  parseFloat(amount) === s.value
                    ? 'border-info bg-info/5'
                    : 'border-border hover:border-border-hover'
                }`}
              >
                <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">{s.label}</p>
                <p className="font-bold text-lg text-text-primary mt-1">{formatCurrency(s.value)}</p>
              </motion.button>
            ))}
          </div>

          {/* Custom Amount Input */}
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-2">
              Monto personalizado
            </label>
            <div className="relative">
              <span className="absolute left-4 top-1/2 -translate-y-1/2 text-text-muted font-medium">RD$</span>
              <input
                type="number"
                className="input pl-14 text-2xl font-bold h-16"
                placeholder="0.00"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                autoFocus
              />
            </div>
          </div>

          {/* Pay Button */}
          <Button
            className="w-full h-14 text-lg"
            onClick={handlePay}
            isLoading={loading}
            disabled={!amount || parseFloat(amount) <= 0}
          >
            {!loading && <Check className="w-5 h-5" />}
            Confirmar Pago
          </Button>
        </div>
      </motion.div>
    </motion.div>
  )
}

export default function Loans() {
  const navigate = useNavigate()
  const [loans, setLoans] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')
  const [quickPayLoan, setQuickPayLoan] = useState(null)

  useEffect(() => {
    fetchLoans()
  }, [filter])

  const fetchLoans = async () => {
    try {
      const params = filter !== 'all' ? { status: filter } : {}
      const { data } = await loansApi.getAll(params)
      setLoans(data)
    } catch (error) {
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const filters = [
    { value: 'all', label: 'Todos', color: 'bg-text-secondary' },
    { value: 'activo', label: 'Activos', color: 'bg-info' },
    { value: 'atrasado', label: 'Atrasados', color: 'bg-warning' },
    { value: 'vencido', label: 'Vencidos', color: 'bg-danger' },
    { value: 'pagado', label: 'Pagados', color: 'bg-success' }
  ]

  const handleQuickPaySuccess = () => {
    fetchLoans()
  }

  return (
    <PageTransition>
      <div className="space-y-6">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center justify-between"
        >
          <div>
            <h2 className="text-3xl font-bold text-text-primary tracking-tight">Prestamos</h2>
            <p className="text-text-secondary mt-1">
              {loans.length} prestamo{loans.length !== 1 ? 's' : ''} en total
            </p>
          </div>
          <Button onClick={() => navigate('/loans/new')}>
            <Plus className="w-4 h-4" />
            Nuevo Prestamo
          </Button>
        </motion.div>

        {/* Filters */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="flex gap-2 overflow-x-auto pb-2 scrollbar-hide"
        >
          {filters.map((f, index) => (
            <motion.button
              key={f.value}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: index * 0.05 }}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setFilter(f.value)}
              className={`px-5 py-2.5 rounded-xl text-sm font-semibold transition-all duration-200 whitespace-nowrap flex items-center gap-2 ${
                filter === f.value
                  ? 'bg-info text-white shadow-glow'
                  : 'bg-white border border-border text-text-secondary hover:border-border-hover hover:text-text-primary'
              }`}
            >
              <span className={`w-2 h-2 rounded-full ${filter === f.value ? 'bg-white' : f.color}`} />
              {f.label}
            </motion.button>
          ))}
        </motion.div>

        {/* Table */}
        <Card hover={false} delay={0.2}>
          <CardContent className="p-0">
            {loading ? (
              <div className="p-8 space-y-4">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="h-16 skeleton rounded-xl" />
                ))}
              </div>
            ) : loans.length === 0 ? (
              <div className="text-center py-16">
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                  className="w-20 h-20 mx-auto mb-4 rounded-2xl bg-bg-secondary flex items-center justify-center"
                >
                  <Wallet className="w-10 h-10 text-text-muted" />
                </motion.div>
                <p className="font-semibold text-text-primary text-lg">No hay prestamos</p>
                <p className="text-text-secondary mt-1 mb-6">Crea tu primer prestamo para comenzar</p>
                <Button onClick={() => navigate('/loans/new')}>
                  <Plus className="w-4 h-4" />
                  Crear prestamo
                </Button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border bg-bg-secondary/30">
                      <th className="text-left p-5 text-xs text-text-secondary uppercase tracking-wider font-semibold">ID</th>
                      <th className="text-left p-5 text-xs text-text-secondary uppercase tracking-wider font-semibold">Monto</th>
                      <th className="text-left p-5 text-xs text-text-secondary uppercase tracking-wider font-semibold">Cuota</th>
                      <th className="text-left p-5 text-xs text-text-secondary uppercase tracking-wider font-semibold">Progreso</th>
                      <th className="text-left p-5 text-xs text-text-secondary uppercase tracking-wider font-semibold">Estado</th>
                      <th className="text-left p-5 text-xs text-text-secondary uppercase tracking-wider font-semibold">Mora</th>
                      <th className="text-right p-5 text-xs text-text-secondary uppercase tracking-wider font-semibold">Accion</th>
                    </tr>
                  </thead>
                  <tbody>
                    {loans.map((loan, index) => (
                      <motion.tr
                        key={loan.id}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: index * 0.03, duration: 0.3 }}
                        className="border-b border-border/50 hover:bg-bg-hover/50 transition-colors group"
                      >
                        <td
                          className="p-5 font-bold cursor-pointer text-info hover:underline"
                          onClick={() => navigate(`/loans/${loan.id}`)}
                        >
                          #{loan.id}
                        </td>
                        <td className="p-5 font-semibold text-text-primary">{formatCurrency(loan.monto)}</td>
                        <td className="p-5 text-text-secondary">{formatCurrency(loan.cuota)}</td>
                        <td className="p-5">
                          <div className="flex items-center gap-3">
                            <div className="w-24 h-2.5 bg-bg-secondary rounded-full overflow-hidden">
                              <motion.div
                                initial={{ width: 0 }}
                                animate={{ width: `${(loan.cuotas_pagadas / loan.periodos) * 100}%` }}
                                transition={{ duration: 0.8, delay: index * 0.05, ease: [0.16, 1, 0.3, 1] }}
                                className="h-full bg-gradient-to-r from-success to-success-light rounded-full"
                              />
                            </div>
                            <span className="text-sm font-medium text-text-secondary whitespace-nowrap">
                              {loan.cuotas_pagadas}/{loan.periodos}
                            </span>
                          </div>
                        </td>
                        <td className="p-5">
                          <Badge variant={getStatusColor(loan.estado)} dot>
                            {getStatusLabel(loan.estado)}
                          </Badge>
                        </td>
                        <td className="p-5">
                          {loan.mora_acumulada > 0 ? (
                            <span className="text-danger flex items-center gap-1.5 font-semibold">
                              <AlertTriangle className="w-4 h-4" />
                              {formatCurrency(loan.mora_acumulada - loan.mora_pagada)}
                            </span>
                          ) : (
                            <span className="text-text-muted">-</span>
                          )}
                        </td>
                        <td className="p-5 text-right">
                          {loan.estado !== 'pagado' ? (
                            <Button
                              size="sm"
                              onClick={(e) => {
                                e.stopPropagation()
                                setQuickPayLoan(loan)
                              }}
                            >
                              <DollarSign className="w-4 h-4" />
                              Pagar
                            </Button>
                          ) : (
                            <Badge variant="success">Completado</Badge>
                          )}
                        </td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Quick Pay Modal */}
        <AnimatePresence>
          {quickPayLoan && (
            <QuickPayModal
              loan={quickPayLoan}
              onClose={() => setQuickPayLoan(null)}
              onSuccess={handleQuickPaySuccess}
            />
          )}
        </AnimatePresence>
      </div>
    </PageTransition>
  )
}
