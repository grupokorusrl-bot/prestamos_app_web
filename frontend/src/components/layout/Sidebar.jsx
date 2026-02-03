import { NavLink, useLocation } from 'react-router-dom'
import { cn } from '@/lib/utils'
import {
  LayoutDashboard,
  Users,
  Wallet,
  CreditCard,
  Calendar,
  MessageSquare,
  Bitcoin,
  DollarSign,
  BarChart3,
  FileCheck,
  Truck,
  MapPin,
  MailCheck,
  FileText,
  Ticket,
  Link,
  Scale,
  Settings,
  LogOut,
  ChevronLeft,
  Sparkles,
  Search,
  Bot,
  Building2,
  Crown
} from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { useState } from 'react'
import useAuthStore from '@/store/authStore'

const baseMenuItems = [
  { icon: LayoutDashboard, label: 'Dashboard', path: '/dashboard' },
  { icon: Calendar, label: 'Ruta Hoy', path: '/rutero' },
  { icon: MapPin, label: 'Rutas del Dia', path: '/daily-routes' },
  { icon: FileText, label: 'Facturacion', path: '/invoices' },
  { icon: Ticket, label: 'POS Loteria', path: '/lottery-pos' },
  { icon: Link, label: 'Solicitudes', path: '/loan-requests' },
  { icon: Scale, label: 'Conciliacion', path: '/reconciliation' },
  { icon: Users, label: 'Clientes', path: '/clients' },
  { icon: Wallet, label: 'Prestamos', path: '/loans' },
  { icon: CreditCard, label: 'Pagos', path: '/payments' },
  { icon: MessageSquare, label: 'WhatsApp', path: '/whatsapp', badge: true },
  { icon: DollarSign, label: 'Cambio USD', path: '/exchange' },
  { icon: Bitcoin, label: 'Crypto', path: '/crypto' },
  { icon: BarChart3, label: 'Reportes', path: '/reports' },
  { icon: FileCheck, label: 'Aprobar Gastos', path: '/expenses-approval' },
  { icon: Truck, label: 'Handoff Driver', path: '/driver-handoff' },
  { icon: MailCheck, label: 'Entregas Recibo', path: '/receipt-deliveries' },
]

const networkItems = [
  { icon: Search, label: 'Credit Bureau', path: '/credit-bureau' },
  { icon: Bot, label: 'Bot WhatsApp', path: '/bot-dashboard' },
  { icon: Building2, label: 'Organizacion', path: '/organization' },
  { icon: Crown, label: 'Planes', path: '/plans' },
]

export default function Sidebar() {
  const [collapsed, setCollapsed] = useState(false)
  const [hoveredItem, setHoveredItem] = useState(null)
  const location = useLocation()
  const { user, logout } = useAuthStore()
  const isCollector = user?.role === 'collector'
  const canApproveExpenses = ['supervisor', 'admin', 'super_admin'].includes(user?.role)
  const isDriver = user?.role === 'driver'
  const menuItems = isCollector
    ? baseMenuItems.filter((item) => !['/expenses-approval', '/driver-handoff', '/receipt-deliveries', '/daily-routes', '/invoices', '/lottery-pos', '/loan-requests', '/reconciliation'].includes(item.path))
    : isDriver
      ? baseMenuItems.filter((item) => item.path === '/driver-handoff')
      : baseMenuItems
        .filter((item) => item.path !== '/rutero')
        .filter((item) => canApproveExpenses ? true : item.path !== '/expenses-approval')
        .filter((item) => canApproveExpenses ? true : item.path !== '/receipt-deliveries')
        .filter((item) => canApproveExpenses ? true : item.path !== '/daily-routes')

  return (
    <motion.aside
      initial={false}
      animate={{ width: collapsed ? 80 : 280 }}
      transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
      className="h-screen bg-white border-r border-border flex flex-col fixed left-0 top-0 z-40"
      style={{
        boxShadow: '4px 0 24px -12px rgba(0, 0, 0, 0.1)',
      }}
    >
      {/* Logo */}
      <div className="h-16 flex items-center justify-between px-4 border-b border-border">
        <AnimatePresence>
          {!collapsed && (
            <motion.div
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              transition={{ duration: 0.2 }}
              className="flex items-center gap-3"
            >
              <div className="relative">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-info to-purple-500 flex items-center justify-center shadow-glow">
                  <Wallet className="w-5 h-5 text-white" />
                </div>
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
                  className="absolute -top-1 -right-1"
                >
                  <Sparkles className="w-3 h-3 text-warning" />
                </motion.div>
              </div>
              <div>
                <span className="font-bold text-text-primary text-lg tracking-tight">Prestamos</span>
                <span className="block text-[10px] text-text-muted font-medium uppercase tracking-wider">Pro Edition</span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => setCollapsed(!collapsed)}
          className="p-2.5 rounded-xl hover:bg-bg-hover text-text-secondary hover:text-text-primary transition-colors"
        >
          <motion.div
            animate={{ rotate: collapsed ? 180 : 0 }}
            transition={{ duration: 0.3 }}
          >
            <ChevronLeft className="w-5 h-5" />
          </motion.div>
        </motion.button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-1 overflow-y-auto scrollbar-hide">
        {/* Main Menu */}
        {menuItems.map((item, index) => {
          const isActive = location.pathname.startsWith(item.path)
          const isHovered = hoveredItem === item.path

          return (
            <NavLink
              key={item.path}
              to={item.path}
              onMouseEnter={() => setHoveredItem(item.path)}
              onMouseLeave={() => setHoveredItem(null)}
              className="block relative"
            >
              <motion.div
                initial={false}
                animate={{
                  backgroundColor: isActive ? 'rgba(59, 130, 246, 0.08)' : isHovered ? 'rgba(0, 0, 0, 0.02)' : 'transparent',
                }}
                transition={{ duration: 0.2 }}
                className={cn(
                  'flex items-center gap-3 px-4 py-3 rounded-xl transition-colors relative overflow-hidden',
                  isActive && 'text-info',
                  !isActive && 'text-text-secondary hover:text-text-primary'
                )}
              >
                {/* Active indicator */}
                <AnimatePresence>
                  {isActive && (
                    <motion.div
                      layoutId="activeIndicator"
                      initial={{ opacity: 0, width: 0 }}
                      animate={{ opacity: 1, width: 3 }}
                      exit={{ opacity: 0, width: 0 }}
                      className="absolute left-0 top-2 bottom-2 bg-info rounded-r-full"
                    />
                  )}
                </AnimatePresence>

                {/* Hover glow */}
                <AnimatePresence>
                  {isHovered && !isActive && (
                    <motion.div
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="absolute inset-0 bg-gradient-to-r from-info/5 to-transparent"
                    />
                  )}
                </AnimatePresence>

                <motion.div
                  whileHover={{ scale: 1.1 }}
                  transition={{ duration: 0.2 }}
                  className="relative z-10"
                >
                  <item.icon className="w-5 h-5 flex-shrink-0" />
                </motion.div>

                <AnimatePresence>
                  {!collapsed && (
                    <motion.span
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, x: -10 }}
                      transition={{ duration: 0.2, delay: 0.05 }}
                      className="font-medium relative z-10"
                    >
                      {item.label}
                    </motion.span>
                  )}
                </AnimatePresence>

                {item.badge && (
                  <motion.span
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    className={cn(
                      'w-2 h-2 bg-danger rounded-full shadow-glow-danger',
                      collapsed ? 'absolute top-2 right-2' : 'ml-auto'
                    )}
                  />
                )}
              </motion.div>

              {/* Tooltip for collapsed state */}
              <AnimatePresence>
                {collapsed && isHovered && (
                  <motion.div
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -10 }}
                    className="absolute left-full top-1/2 -translate-y-1/2 ml-3 px-3 py-1.5 bg-gray-900 text-white text-sm font-medium rounded-lg whitespace-nowrap z-50"
                  >
                    {item.label}
                    <div className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-1 w-2 h-2 bg-gray-900 rotate-45" />
                  </motion.div>
                )}
              </AnimatePresence>
            </NavLink>
          )
        })}

        {/* Divider */}
        <div className="my-3 mx-4 border-t border-border" />

        {/* Network Section Label */}
        <AnimatePresence>
          {!collapsed && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="px-4 py-2"
            >
              <span className="text-[10px] font-semibold uppercase tracking-wider text-text-muted">
                Red de Credito
              </span>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Network Items */}
        {networkItems.map((item, index) => {
          const isActive = location.pathname.startsWith(item.path)
          const isHovered = hoveredItem === item.path

          return (
            <NavLink
              key={item.path}
              to={item.path}
              onMouseEnter={() => setHoveredItem(item.path)}
              onMouseLeave={() => setHoveredItem(null)}
              className="block relative"
            >
              <motion.div
                initial={false}
                animate={{
                  backgroundColor: isActive ? 'rgba(16, 185, 129, 0.08)' : isHovered ? 'rgba(0, 0, 0, 0.02)' : 'transparent',
                }}
                transition={{ duration: 0.2 }}
                className={cn(
                  'flex items-center gap-3 px-4 py-3 rounded-xl transition-colors relative overflow-hidden',
                  isActive && 'text-success',
                  !isActive && 'text-text-secondary hover:text-text-primary'
                )}
              >
                {/* Active indicator */}
                <AnimatePresence>
                  {isActive && (
                    <motion.div
                      initial={{ opacity: 0, width: 0 }}
                      animate={{ opacity: 1, width: 3 }}
                      exit={{ opacity: 0, width: 0 }}
                      className="absolute left-0 top-2 bottom-2 bg-success rounded-r-full"
                    />
                  )}
                </AnimatePresence>

                <motion.div
                  whileHover={{ scale: 1.1 }}
                  transition={{ duration: 0.2 }}
                  className="relative z-10"
                >
                  <item.icon className="w-5 h-5 flex-shrink-0" />
                </motion.div>

                <AnimatePresence>
                  {!collapsed && (
                    <motion.span
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, x: -10 }}
                      transition={{ duration: 0.2, delay: 0.05 }}
                      className="font-medium relative z-10"
                    >
                      {item.label}
                    </motion.span>
                  )}
                </AnimatePresence>
              </motion.div>

              {/* Tooltip for collapsed state */}
              <AnimatePresence>
                {collapsed && isHovered && (
                  <motion.div
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -10 }}
                    className="absolute left-full top-1/2 -translate-y-1/2 ml-3 px-3 py-1.5 bg-gray-900 text-white text-sm font-medium rounded-lg whitespace-nowrap z-50"
                  >
                    {item.label}
                    <div className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-1 w-2 h-2 bg-gray-900 rotate-45" />
                  </motion.div>
                )}
              </AnimatePresence>
            </NavLink>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="p-3 border-t border-border space-y-1">
        <NavLink
          to="/settings"
          className={({ isActive }) => cn(
            'flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200',
            isActive ? 'text-info bg-info/8' : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          )}
        >
          <Settings className="w-5 h-5" />
          <AnimatePresence>
            {!collapsed && (
              <motion.span
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="font-medium"
              >
                Configuracion
              </motion.span>
            )}
          </AnimatePresence>
        </NavLink>

        <motion.button
          whileHover={{ scale: 1.01 }}
          whileTap={{ scale: 0.99 }}
          onClick={logout}
          className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-text-secondary hover:text-danger hover:bg-danger/8 transition-all duration-200"
        >
          <LogOut className="w-5 h-5" />
          <AnimatePresence>
            {!collapsed && (
              <motion.span
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="font-medium"
              >
                Cerrar sesion
              </motion.span>
            )}
          </AnimatePresence>
        </motion.button>

        {/* User Card */}
        <AnimatePresence>
          {!collapsed && user && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 10 }}
              className="mt-3 p-4 rounded-xl bg-gradient-to-br from-bg-secondary to-bg-hover border border-border"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-gradient-to-br from-info to-purple-500 flex items-center justify-center text-white font-bold text-sm">
                  {(user.full_name || user.username || 'U')[0].toUpperCase()}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-semibold text-text-primary truncate">
                    {user.full_name || user.username}
                  </p>
                  <p className="text-xs text-text-muted truncate">{user.email}</p>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.aside>
  )
}
