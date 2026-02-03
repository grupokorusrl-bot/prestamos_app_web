import { useState, useEffect, useCallback, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search, User, Wallet, CreditCard, Plus, Settings, BarChart3,
  MessageSquare, DollarSign, Users, Command, ArrowRight
} from 'lucide-react'
import { clientsApi } from '@/lib/api'
import { formatCedula } from '@/lib/utils'

const quickActions = [
  { id: 'new-client', label: 'Nuevo Cliente', icon: Plus, path: '/clients/new', category: 'Acciones' },
  { id: 'new-loan', label: 'Nuevo Prestamo', icon: Wallet, path: '/loans/new', category: 'Acciones' },
  { id: 'payments', label: 'Registrar Pago', icon: DollarSign, path: '/payments', category: 'Acciones' },
  { id: 'dashboard', label: 'Dashboard', icon: BarChart3, path: '/dashboard', category: 'Navegacion' },
  { id: 'clients', label: 'Clientes', icon: Users, path: '/clients', category: 'Navegacion' },
  { id: 'loans', label: 'Prestamos', icon: Wallet, path: '/loans', category: 'Navegacion' },
  { id: 'whatsapp', label: 'WhatsApp', icon: MessageSquare, path: '/whatsapp', category: 'Navegacion' },
  { id: 'reports', label: 'Reportes', icon: BarChart3, path: '/reports', category: 'Navegacion' },
  { id: 'settings', label: 'Configuracion', icon: Settings, path: '/settings', category: 'Navegacion' },
]

export default function CommandPalette() {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(false)
  const [selectedIndex, setSelectedIndex] = useState(0)
  const inputRef = useRef(null)
  const navigate = useNavigate()

  // Keyboard shortcut to open
  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault()
        setOpen(true)
      }
      if (e.key === 'Escape') {
        setOpen(false)
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  // Focus input when opened
  useEffect(() => {
    if (open && inputRef.current) {
      inputRef.current.focus()
    }
    if (!open) {
      setQuery('')
      setClients([])
      setSelectedIndex(0)
    }
  }, [open])

  // Search clients when query changes
  useEffect(() => {
    if (query.length < 2) {
      setClients([])
      return
    }

    const searchClients = async () => {
      setLoading(true)
      try {
        const { data } = await clientsApi.search({ q: query, per_page: 5 })
        setClients(data.clients || [])
      } catch (e) {
        console.error(e)
      } finally {
        setLoading(false)
      }
    }

    const debounce = setTimeout(searchClients, 200)
    return () => clearTimeout(debounce)
  }, [query])

  // Filter quick actions
  const filteredActions = quickActions.filter(action =>
    action.label.toLowerCase().includes(query.toLowerCase())
  )

  // All results combined
  const allResults = [
    ...clients.map(c => ({ type: 'client', data: c })),
    ...filteredActions.map(a => ({ type: 'action', data: a }))
  ]

  // Navigate on select
  const handleSelect = useCallback((item) => {
    if (item.type === 'client') {
      navigate(`/clients/${item.data.id}`)
    } else {
      navigate(item.data.path)
    }
    setOpen(false)
  }, [navigate])

  // Keyboard navigation
  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelectedIndex(i => Math.min(i + 1, allResults.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelectedIndex(i => Math.max(i - 1, 0))
    } else if (e.key === 'Enter' && allResults[selectedIndex]) {
      handleSelect(allResults[selectedIndex])
    }
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-black/50 backdrop-blur-sm z-[100] flex items-start justify-center pt-[15vh]"
          onClick={() => setOpen(false)}
        >
          <motion.div
            initial={{ scale: 0.95, opacity: 0, y: -20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            exit={{ scale: 0.95, opacity: 0, y: -20 }}
            transition={{ type: 'spring', stiffness: 400, damping: 30 }}
            className="bg-white rounded-2xl w-full max-w-xl overflow-hidden shadow-premium"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Search Input */}
            <div className="flex items-center gap-3 p-4 border-b border-border">
              <Search className="w-5 h-5 text-text-muted" />
              <input
                ref={inputRef}
                type="text"
                placeholder="Buscar cliente, accion o navegar..."
                className="flex-1 bg-transparent border-none outline-none text-lg text-text-primary placeholder:text-text-muted"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={handleKeyDown}
              />
              <kbd className="px-2 py-1 text-xs bg-bg-secondary rounded-lg text-text-muted font-mono">ESC</kbd>
            </div>

            {/* Results */}
            <div className="max-h-[400px] overflow-y-auto">
              {loading && (
                <div className="p-4 text-center text-text-muted">Buscando...</div>
              )}

              {!loading && query.length >= 2 && clients.length > 0 && (
                <div className="p-2">
                  <p className="px-3 py-2 text-xs font-semibold text-text-muted uppercase tracking-wider">
                    Clientes
                  </p>
                  {clients.map((client, index) => (
                    <motion.button
                      key={client.id}
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.03 }}
                      onClick={() => handleSelect({ type: 'client', data: client })}
                      className={`w-full flex items-center gap-3 p-3 rounded-xl text-left transition-colors ${
                        selectedIndex === index ? 'bg-info/10 text-info' : 'hover:bg-bg-hover'
                      }`}
                    >
                      <div className="w-10 h-10 rounded-xl bg-bg-secondary flex items-center justify-center">
                        <User className="w-5 h-5 text-text-muted" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-text-primary truncate">
                          {client.nombre} {client.apellido}
                        </p>
                        <p className="text-sm text-text-muted font-mono">
                          {formatCedula(client.cedula)}
                        </p>
                      </div>
                      <ArrowRight className="w-4 h-4 text-text-muted" />
                    </motion.button>
                  ))}
                </div>
              )}

              {/* Quick Actions */}
              {filteredActions.length > 0 && (
                <div className="p-2 border-t border-border">
                  <p className="px-3 py-2 text-xs font-semibold text-text-muted uppercase tracking-wider">
                    Acciones Rapidas
                  </p>
                  {filteredActions.slice(0, 6).map((action, index) => {
                    const resultIndex = clients.length + index
                    return (
                      <motion.button
                        key={action.id}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: index * 0.03 }}
                        onClick={() => handleSelect({ type: 'action', data: action })}
                        className={`w-full flex items-center gap-3 p-3 rounded-xl text-left transition-colors ${
                          selectedIndex === resultIndex ? 'bg-info/10 text-info' : 'hover:bg-bg-hover'
                        }`}
                      >
                        <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                          action.category === 'Acciones' ? 'bg-info/10' : 'bg-bg-secondary'
                        }`}>
                          <action.icon className={`w-5 h-5 ${
                            action.category === 'Acciones' ? 'text-info' : 'text-text-muted'
                          }`} />
                        </div>
                        <div className="flex-1">
                          <p className="font-semibold text-text-primary">{action.label}</p>
                        </div>
                        <ArrowRight className="w-4 h-4 text-text-muted" />
                      </motion.button>
                    )
                  })}
                </div>
              )}

              {!loading && query.length < 2 && (
                <div className="p-6 text-center">
                  <div className="w-12 h-12 mx-auto mb-3 rounded-xl bg-bg-secondary flex items-center justify-center">
                    <Command className="w-6 h-6 text-text-muted" />
                  </div>
                  <p className="text-text-secondary">Escribe para buscar clientes o acciones</p>
                  <p className="text-sm text-text-muted mt-1">Usa las flechas para navegar</p>
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="p-3 border-t border-border bg-bg-secondary/50 flex items-center justify-between text-xs text-text-muted">
              <div className="flex items-center gap-4">
                <span className="flex items-center gap-1">
                  <kbd className="px-1.5 py-0.5 bg-white rounded border border-border">↑</kbd>
                  <kbd className="px-1.5 py-0.5 bg-white rounded border border-border">↓</kbd>
                  navegar
                </span>
                <span className="flex items-center gap-1">
                  <kbd className="px-1.5 py-0.5 bg-white rounded border border-border">↵</kbd>
                  seleccionar
                </span>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
