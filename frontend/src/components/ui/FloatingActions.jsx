import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { Plus, X, User, Wallet, DollarSign, Search } from 'lucide-react'

const actions = [
  { id: 'search', icon: Search, label: 'Buscar', action: 'search', color: 'bg-purple-500' },
  { id: 'payment', icon: DollarSign, label: 'Pago', path: '/payments', color: 'bg-green-500' },
  { id: 'loan', icon: Wallet, label: 'Prestamo', path: '/loans/new', color: 'bg-blue-500' },
  { id: 'client', icon: User, label: 'Cliente', path: '/clients/new', color: 'bg-orange-500' },
]

export default function FloatingActions() {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()

  const handleAction = (action) => {
    if (action.action === 'search') {
      // Trigger command palette
      window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', metaKey: true }))
    } else if (action.path) {
      navigate(action.path)
    }
    setOpen(false)
  }

  return (
    <div className="fixed bottom-6 right-6 z-50 md:hidden">
      <AnimatePresence>
        {open && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/20"
              onClick={() => setOpen(false)}
            />

            {/* Action buttons */}
            <div className="absolute bottom-16 right-0 flex flex-col-reverse gap-3 items-end">
              {actions.map((action, index) => (
                <motion.button
                  key={action.id}
                  initial={{ opacity: 0, scale: 0, y: 20 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0, y: 20 }}
                  transition={{ delay: index * 0.05, type: 'spring', stiffness: 400, damping: 25 }}
                  onClick={() => handleAction(action)}
                  className="flex items-center gap-3"
                >
                  <span className="px-3 py-1.5 bg-white rounded-lg shadow-lg text-sm font-medium text-text-primary">
                    {action.label}
                  </span>
                  <div className={`w-12 h-12 rounded-full ${action.color} shadow-lg flex items-center justify-center`}>
                    <action.icon className="w-5 h-5 text-white" />
                  </div>
                </motion.button>
              ))}
            </div>
          </>
        )}
      </AnimatePresence>

      {/* Main FAB */}
      <motion.button
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
        onClick={() => setOpen(!open)}
        className="w-14 h-14 rounded-full bg-info shadow-glow flex items-center justify-center"
      >
        <motion.div
          animate={{ rotate: open ? 45 : 0 }}
          transition={{ duration: 0.2 }}
        >
          {open ? (
            <X className="w-6 h-6 text-white" />
          ) : (
            <Plus className="w-6 h-6 text-white" />
          )}
        </motion.div>
      </motion.button>
    </div>
  )
}
