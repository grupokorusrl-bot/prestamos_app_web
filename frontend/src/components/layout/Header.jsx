import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { Search, Bell, Plus, User, Wallet, CreditCard, Command } from 'lucide-react'
import Button from '@/components/ui/Button'

export default function Header() {
  const navigate = useNavigate()
  const [showQuickActions, setShowQuickActions] = useState(false)
  const quickActionsRef = useRef(null)

  // Open command palette
  const openSearch = () => {
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', metaKey: true }))
  }

  // Close on click outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (quickActionsRef.current && !quickActionsRef.current.contains(e.target)) {
        setShowQuickActions(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const quickActions = [
    { icon: User, label: 'Nuevo Cliente', path: '/clients/new', color: 'from-orange-400 to-orange-600' },
    { icon: Wallet, label: 'Nuevo Prestamo', path: '/loans/new', color: 'from-blue-400 to-blue-600' },
    { icon: CreditCard, label: 'Registrar Pago', path: '/payments', color: 'from-green-400 to-green-600' },
  ]

  return (
    <header className="h-16 bg-white/80 backdrop-blur-xl border-b border-border flex items-center justify-between px-6 sticky top-0 z-30">
      {/* Search Button - Opens Command Palette */}
      <div className="flex-1 max-w-xl">
        <motion.button
          whileHover={{ scale: 1.01 }}
          whileTap={{ scale: 0.99 }}
          onClick={openSearch}
          className="w-full flex items-center gap-3 px-4 py-2.5 bg-bg-secondary/80 border border-border rounded-xl text-text-muted hover:border-border-hover hover:bg-bg-secondary transition-all duration-200"
        >
          <Search className="w-4 h-4" />
          <span className="text-sm">Buscar cliente o accion...</span>
          <div className="ml-auto hidden sm:flex items-center gap-1 px-2 py-1 text-xs bg-white rounded-lg border border-border">
            <Command className="w-3 h-3" />
            <span>K</span>
          </div>
        </motion.button>
      </div>

      {/* Right Side Actions */}
      <div className="flex items-center gap-3 ml-6">
        {/* Quick Actions */}
        <div className="relative" ref={quickActionsRef}>
          <Button
            onClick={() => setShowQuickActions(!showQuickActions)}
            className="gap-2"
          >
            <Plus className="w-4 h-4" />
            <span className="hidden sm:inline">Nuevo</span>
          </Button>

          <AnimatePresence>
            {showQuickActions && (
              <motion.div
                initial={{ opacity: 0, scale: 0.95, y: -8 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.95, y: -8 }}
                transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
                className="absolute right-0 top-14 w-64 bg-white border border-border rounded-2xl shadow-premium overflow-hidden"
              >
                <div className="p-2">
                  {quickActions.map((action, index) => (
                    <motion.button
                      key={action.path}
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.05 }}
                      onClick={() => {
                        navigate(action.path)
                        setShowQuickActions(false)
                      }}
                      className="w-full flex items-center gap-3 px-3 py-3 rounded-xl hover:bg-bg-hover transition-all duration-200 text-left group"
                    >
                      <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${action.color} flex items-center justify-center shadow-soft`}>
                        <action.icon className="w-5 h-5 text-white" />
                      </div>
                      <span className="font-semibold text-text-primary">{action.label}</span>
                    </motion.button>
                  ))}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Notifications */}
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => navigate('/whatsapp')}
          className="relative p-2.5 rounded-xl hover:bg-bg-hover text-text-secondary hover:text-text-primary transition-colors"
        >
          <Bell className="w-5 h-5" />
          <span className="notification-dot animate" />
        </motion.button>
      </div>
    </header>
  )
}
