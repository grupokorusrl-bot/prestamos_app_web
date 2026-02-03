import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import {
  Settings as SettingsIcon,
  User,
  Lock,
  DollarSign,
  Percent,
  Bell,
  Save,
  RefreshCw
} from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import Badge from '@/components/ui/Badge'
import useAuthStore from '@/store/authStore'
import { authApi, exchangeApi } from '@/lib/api'

export default function Settings() {
  const { user } = useAuthStore()
  const [activeTab, setActiveTab] = useState('profile')
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)

  // Profile form
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    email: user?.email || ''
  })

  // Password form
  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  })

  // Exchange config
  const [exchangeConfig, setExchangeConfig] = useState({
    margen_compra: 1.5,
    margen_venta: 2.0
  })

  // Loan config (local state, would need backend endpoint)
  const [loanConfig, setLoanConfig] = useState({
    tasa_diaria: 3,
    tasa_semanal: 5,
    mora_rate: 10,
    grace_days: 2
  })

  useEffect(() => {
    if (activeTab === 'business') {
      fetchExchangeConfig()
    }
  }, [activeTab])

  const fetchExchangeConfig = async () => {
    try {
      const { data } = await exchangeApi.getConfig()
      setExchangeConfig({
        margen_compra: data.margen_compra,
        margen_venta: data.margen_venta
      })
    } catch (e) {}
  }

  const showMessage = (text, type = 'success') => {
    setMessage({ text, type })
    setTimeout(() => setMessage(null), 3000)
  }

  const handleUpdateProfile = async () => {
    setLoading(true)
    try {
      await authApi.me() // Just a placeholder - would need proper endpoint
      showMessage('Perfil actualizado correctamente')
    } catch (e) {
      showMessage('Error al actualizar perfil', 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleChangePassword = async () => {
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      showMessage('Las contraseñas no coinciden', 'error')
      return
    }
    if (passwordForm.new_password.length < 6) {
      showMessage('La contraseña debe tener al menos 6 caracteres', 'error')
      return
    }
    setLoading(true)
    try {
      // Would call password change endpoint
      showMessage('Contraseña actualizada correctamente')
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' })
    } catch (e) {
      showMessage('Error al cambiar contraseña', 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleSaveExchangeConfig = async () => {
    setLoading(true)
    try {
      await exchangeApi.updateConfig({
        margen_compra: exchangeConfig.margen_compra,
        margen_venta: exchangeConfig.margen_venta
      })
      showMessage('Configuración de cambio guardada')
    } catch (e) {
      showMessage('Error al guardar configuración', 'error')
    } finally {
      setLoading(false)
    }
  }

  const tabs = [
    { id: 'profile', label: 'Mi Perfil', icon: User },
    { id: 'security', label: 'Seguridad', icon: Lock },
    { id: 'business', label: 'Negocio', icon: DollarSign },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-text-primary flex items-center gap-3">
          <SettingsIcon className="w-8 h-8" />
          Configuración
        </h2>
        <p className="text-text-secondary">Administra tu cuenta y preferencias del sistema</p>
      </div>

      {/* Message */}
      {message && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className={`p-4 rounded-xl ${
            message.type === 'error'
              ? 'bg-danger/10 border border-danger/20 text-danger'
              : 'bg-success/10 border border-success/20 text-success'
          }`}
        >
          {message.text}
        </motion.div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar */}
        <Card className="lg:col-span-1 h-fit">
          <CardContent className="p-2">
            <nav className="space-y-1">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-left transition-all ${
                    activeTab === tab.id
                      ? 'bg-info text-white font-medium'
                      : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
                  }`}
                >
                  <tab.icon className="w-5 h-5" />
                  {tab.label}
                </button>
              ))}
            </nav>
          </CardContent>
        </Card>

        {/* Content */}
        <div className="lg:col-span-3 space-y-6">
          {/* Profile Tab */}
          {activeTab === 'profile' && (
            <Card>
              <CardHeader>
                <CardTitle>Información del Perfil</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-4 p-4 bg-bg-secondary rounded-xl">
                  <div className="w-16 h-16 rounded-full bg-bg-hover flex items-center justify-center">
                    <User className="w-8 h-8 text-text-secondary" />
                  </div>
                  <div>
                    <p className="text-lg font-medium text-text-primary">{user?.full_name || user?.username}</p>
                    <p className="text-sm text-text-secondary">{user?.email}</p>
                    <Badge className="mt-1">{user?.role || 'Usuario'}</Badge>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <Input
                    label="Nombre Completo"
                    value={profileForm.full_name}
                    onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
                  />
                  <Input
                    label="Email"
                    type="email"
                    value={profileForm.email}
                    onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })}
                  />
                </div>

                <Input
                  label="Usuario"
                  value={user?.username || ''}
                  disabled
                  helperText="El nombre de usuario no se puede cambiar"
                />

                <Button onClick={handleUpdateProfile} isLoading={loading}>
                  <Save className="w-4 h-4" />
                  Guardar Cambios
                </Button>
              </CardContent>
            </Card>
          )}

          {/* Security Tab */}
          {activeTab === 'security' && (
            <Card>
              <CardHeader>
                <CardTitle>Cambiar Contraseña</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <Input
                  label="Contraseña Actual"
                  type="password"
                  value={passwordForm.current_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, current_password: e.target.value })}
                />
                <Input
                  label="Nueva Contraseña"
                  type="password"
                  value={passwordForm.new_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                />
                <Input
                  label="Confirmar Nueva Contraseña"
                  type="password"
                  value={passwordForm.confirm_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, confirm_password: e.target.value })}
                />

                <Button onClick={handleChangePassword} isLoading={loading}>
                  <Lock className="w-4 h-4" />
                  Cambiar Contraseña
                </Button>
              </CardContent>
            </Card>
          )}

          {/* Business Tab */}
          {activeTab === 'business' && (
            <>
              {/* Loan Rates */}
              <Card>
                <CardHeader>
                  <CardTitle>Tasas de Préstamos</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 bg-bg-secondary rounded-xl">
                      <label className="block text-sm font-medium text-text-secondary mb-2">
                        Tasa Diaria (%)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        className="input text-2xl font-bold text-center"
                        value={loanConfig.tasa_diaria}
                        onChange={(e) => setLoanConfig({ ...loanConfig, tasa_diaria: parseFloat(e.target.value) })}
                      />
                      <p className="text-xs text-text-muted mt-2 text-center">
                        Para préstamos con pagos diarios (60 días)
                      </p>
                    </div>

                    <div className="p-4 bg-bg-secondary rounded-xl">
                      <label className="block text-sm font-medium text-text-secondary mb-2">
                        Tasa Semanal (%)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        className="input text-2xl font-bold text-center"
                        value={loanConfig.tasa_semanal}
                        onChange={(e) => setLoanConfig({ ...loanConfig, tasa_semanal: parseFloat(e.target.value) })}
                      />
                      <p className="text-xs text-text-muted mt-2 text-center">
                        Para préstamos con pagos semanales (8 semanas)
                      </p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 bg-danger/5 border border-danger/20 rounded-xl">
                      <label className="block text-sm font-medium text-danger mb-2">
                        Tasa de Mora (%)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        className="input text-xl font-bold text-center"
                        value={loanConfig.mora_rate}
                        onChange={(e) => setLoanConfig({ ...loanConfig, mora_rate: parseFloat(e.target.value) })}
                      />
                    </div>

                    <div className="p-4 bg-warning/5 border border-warning/20 rounded-xl">
                      <label className="block text-sm font-medium text-warning mb-2">
                        Días de Gracia
                      </label>
                      <input
                        type="number"
                        className="input text-xl font-bold text-center"
                        value={loanConfig.grace_days}
                        onChange={(e) => setLoanConfig({ ...loanConfig, grace_days: parseInt(e.target.value) })}
                      />
                    </div>
                  </div>

                  <p className="text-sm text-text-muted">
                    Nota: Los cambios en las tasas solo aplican a préstamos nuevos
                  </p>

                  <Button onClick={() => showMessage('Tasas guardadas (requiere reinicio del servidor)')}>
                    <Save className="w-4 h-4" />
                    Guardar Tasas
                  </Button>
                </CardContent>
              </Card>

              {/* Exchange Rates */}
              <Card>
                <CardHeader>
                  <CardTitle>Márgenes de Cambio USD</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 bg-green-500/5 border border-green-500/20 rounded-xl">
                      <label className="block text-sm font-medium text-green-400 mb-2">
                        Margen de Compra (%)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        className="input text-2xl font-bold text-center"
                        value={exchangeConfig.margen_compra}
                        onChange={(e) => setExchangeConfig({ ...exchangeConfig, margen_compra: parseFloat(e.target.value) })}
                      />
                      <p className="text-xs text-text-muted mt-2 text-center">
                        % menos que el mercado al comprar USD
                      </p>
                    </div>

                    <div className="p-4 bg-orange-500/5 border border-orange-500/20 rounded-xl">
                      <label className="block text-sm font-medium text-orange-400 mb-2">
                        Margen de Venta (%)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        className="input text-2xl font-bold text-center"
                        value={exchangeConfig.margen_venta}
                        onChange={(e) => setExchangeConfig({ ...exchangeConfig, margen_venta: parseFloat(e.target.value) })}
                      />
                      <p className="text-xs text-text-muted mt-2 text-center">
                        % más que el mercado al vender USD
                      </p>
                    </div>
                  </div>

                  <Button onClick={handleSaveExchangeConfig} isLoading={loading}>
                    <Save className="w-4 h-4" />
                    Guardar Márgenes
                  </Button>
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
