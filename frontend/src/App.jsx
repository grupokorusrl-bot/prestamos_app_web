import { Routes, Route, Navigate } from 'react-router-dom'
import useAuthStore, { useHasHydrated } from '@/store/authStore'
import Layout from '@/components/layout/Layout'
import Login from '@/pages/Login'
import Dashboard from '@/pages/Dashboard'
import Clients from '@/pages/Clients'
import ClientDetail from '@/pages/ClientDetail'
import NewClient from '@/pages/NewClient'
import Loans from '@/pages/Loans'
import LoanDetail from '@/pages/LoanDetail'
import NewLoan from '@/pages/NewLoan'
import Payments from '@/pages/Payments'
import WhatsApp from '@/pages/WhatsApp'
import Crypto from '@/pages/Crypto'
import Exchange from '@/pages/Exchange'
import Reports from '@/pages/Reports'
import Settings from '@/pages/Settings'
import CreditBureau from '@/pages/CreditBureau'
import BotDashboard from '@/pages/BotDashboard'
import OrganizationSettings from '@/pages/OrganizationSettings'
import Plans from '@/pages/Plans'
import RuteroToday from '@/pages/RuteroToday'
import SupervisorExpenses from '@/pages/SupervisorExpenses'
import DriverHandoff from '@/pages/DriverHandoff'
import ReceiptDeliveries from '@/pages/ReceiptDeliveries'
import DailyRoutes from '@/pages/DailyRoutes'
import Invoices from '@/pages/Invoices'
import LotteryPOS from '@/pages/LotteryPOS'
import LoanRequests from '@/pages/LoanRequests'
import Reconciliation from '@/pages/Reconciliation'
import PublicLoanRequest from '@/pages/PublicLoanRequest'

// Protected Route - verifica autenticación
function ProtectedRoute({ children }) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  const token = useAuthStore((state) => state.token)

  // Si no hay token, redirigir a login
  if (!token) {
    return <Navigate to="/login" replace />
  }

  return children
}

export default function App() {
  const hasHydrated = useHasHydrated()
  const token = useAuthStore((state) => state.token)

  // Esperar a que zustand cargue el estado desde localStorage
  if (!hasHydrated) {
    return (
      <div className="min-h-screen bg-bg-primary flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-info border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  return (
    <Routes>
      {/* Public routes */}
      <Route
        path="/login"
        element={token ? <Navigate to="/dashboard" replace /> : <Login />}
      />
      <Route path="/loan-request/:token" element={<PublicLoanRequest />} />

      {/* Protected routes */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />

        {/* Clients */}
        <Route path="clients" element={<Clients />} />
        <Route path="clients/new" element={<NewClient />} />
        <Route path="clients/:id" element={<ClientDetail />} />

        {/* Loans */}
        <Route path="loans" element={<Loans />} />
        <Route path="loans/new" element={<NewLoan />} />
        <Route path="loans/:id" element={<LoanDetail />} />

        {/* Payments */}
        <Route path="payments" element={<Payments />} />
        <Route path="rutero" element={<RuteroToday />} />
        <Route path="expenses-approval" element={<SupervisorExpenses />} />
        <Route path="driver-handoff" element={<DriverHandoff />} />
        <Route path="receipt-deliveries" element={<ReceiptDeliveries />} />
        <Route path="daily-routes" element={<DailyRoutes />} />
        <Route path="invoices" element={<Invoices />} />
        <Route path="lottery-pos" element={<LotteryPOS />} />
        <Route path="loan-requests" element={<LoanRequests />} />
        <Route path="reconciliation" element={<Reconciliation />} />

        {/* WhatsApp */}
        <Route path="whatsapp" element={<WhatsApp />} />

        {/* Crypto */}
        <Route path="crypto" element={<Crypto />} />

        {/* Exchange */}
        <Route path="exchange" element={<Exchange />} />

        {/* Reports */}
        <Route path="reports" element={<Reports />} />

        {/* Settings */}
        <Route path="settings" element={<Settings />} />

        {/* Credit Bureau */}
        <Route path="credit-bureau" element={<CreditBureau />} />

        {/* Bot Dashboard */}
        <Route path="bot-dashboard" element={<BotDashboard />} />

        {/* Organization Settings */}
        <Route path="organization" element={<OrganizationSettings />} />

        {/* Plans */}
        <Route path="plans" element={<Plans />} />
      </Route>

      {/* Catch all */}
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}
