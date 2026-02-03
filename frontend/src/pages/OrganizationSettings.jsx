import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Building2,
  Users,
  Settings,
  Shield,
  Mail,
  Phone,
  MapPin,
  CreditCard,
  UserPlus,
  Trash2,
  Edit2,
  Check,
  X,
  RefreshCw,
  Crown,
  AlertTriangle
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import { organizationsApi } from '@/lib/api'
import useAuthStore from '@/store/authStore'

export default function OrganizationSettings() {
  const { user, organization, fetchOrganization } = useAuthStore()
  const [users, setUsers] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('general')
  const [editingOrg, setEditingOrg] = useState(false)
  const [orgData, setOrgData] = useState({})
  const [showInviteModal, setShowInviteModal] = useState(false)
  const [inviteData, setInviteData] = useState({
    email: '',
    username: '',
    password: '',
    full_name: '',
    role: 'agent'
  })

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [usersRes, statsRes] = await Promise.all([
        organizationsApi.getUsers(),
        organizationsApi.getStats()
      ])
      setUsers(usersRes.data)
      setStats(statsRes.data)
      if (organization) {
        setOrgData({
          name: organization.name,
          phone: organization.phone,
          email: organization.email,
          address: organization.address
        })
      }
    } catch (error) {
      console.error('Error loading organization data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleUpdateOrg = async () => {
    try {
      await organizationsApi.updateCurrent(orgData)
      await fetchOrganization()
      setEditingOrg(false)
    } catch (error) {
      alert('Error actualizando: ' + (error.response?.data?.detail || error.message))
    }
  }

  const handleInviteUser = async () => {
    try {
      await organizationsApi.inviteUser(inviteData)
      setShowInviteModal(false)
      setInviteData({ email: '', username: '', password: '', full_name: '', role: 'agent' })
      loadData()
    } catch (error) {
      alert('Error invitando usuario: ' + (error.response?.data?.detail || error.message))
    }
  }

  const handleRemoveUser = async (userId) => {
    if (!confirm('Esta seguro de eliminar este usuario?')) return
    try {
      await organizationsApi.removeUser(userId)
      loadData()
    } catch (error) {
      alert('Error: ' + (error.response?.data?.detail || error.message))
    }
  }

  const getRoleColor = (role) => {
    switch (role) {
      case 'super_admin': return 'text-purple-500 bg-purple-500/10'
      case 'admin': return 'text-info bg-info/10'
      case 'collector': return 'text-warning bg-warning/10'
      default: return 'text-text-secondary bg-bg-secondary'
    }
  }

  const getRoleLabel = (role) => {
    const labels = {
      'super_admin': 'Super Admin',
      'admin': 'Administrador',
      'collector': 'Cobrador',
      'agent': 'Agente'
    }
    return labels[role] || role
  }

  const isAdmin = user?.role === 'admin' || user?.role === 'super_admin'

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <RefreshCw className="w-8 h-8 animate-spin text-info" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text-primary flex items-center gap-3">
            <Building2 className="w-8 h-8 text-info" />
            {organization?.name || 'Mi Organizacion'}
          </h1>
          <p className="text-text-secondary mt-1">
            Configuracion y administracion de la organizacion
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            organization?.plan === 'premium' ? 'bg-warning/10 text-warning' : 'bg-bg-secondary text-text-muted'
          }`}>
            Plan {organization?.plan?.charAt(0).toUpperCase() + organization?.plan?.slice(1)}
          </span>
        </div>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-info/10 flex items-center justify-center">
                <Users className="w-5 h-5 text-info" />
              </div>
              <div>
                <p className="text-2xl font-bold text-text-primary">{stats.total_users}</p>
                <p className="text-sm text-text-muted">Usuarios</p>
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-success/10 flex items-center justify-center">
                <Users className="w-5 h-5 text-success" />
              </div>
              <div>
                <p className="text-2xl font-bold text-success">{stats.total_clients}</p>
                <p className="text-sm text-text-muted">Clientes</p>
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-purple-500/10 flex items-center justify-center">
                <CreditCard className="w-5 h-5 text-purple-500" />
              </div>
              <div>
                <p className="text-2xl font-bold text-purple-500">{stats.total_loans}</p>
                <p className="text-sm text-text-muted">Prestamos</p>
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-warning/10 flex items-center justify-center">
                <CreditCard className="w-5 h-5 text-warning" />
              </div>
              <div>
                <p className="text-2xl font-bold text-warning">
                  {stats.active_loans?.count || 0}
                </p>
                <p className="text-sm text-text-muted">Activos</p>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-border pb-3">
        <button
          onClick={() => setActiveTab('general')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'general'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <Building2 className="w-4 h-4 inline mr-2" />
          General
        </button>
        <button
          onClick={() => setActiveTab('users')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'users'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <Users className="w-4 h-4 inline mr-2" />
          Usuarios
        </button>
        <button
          onClick={() => setActiveTab('billing')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'billing'
              ? 'bg-info text-white'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
          }`}
        >
          <CreditCard className="w-4 h-4 inline mr-2" />
          Plan y Facturacion
        </button>
      </div>

      <AnimatePresence mode="wait">
        {activeTab === 'general' && (
          <motion.div
            key="general"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
          >
            <Card className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h3 className="font-semibold text-text-primary">Informacion de la Organizacion</h3>
                {isAdmin && (
                  <Button
                    variant={editingOrg ? 'ghost' : 'secondary'}
                    size="sm"
                    onClick={() => setEditingOrg(!editingOrg)}
                  >
                    {editingOrg ? (
                      <>
                        <X className="w-4 h-4 mr-1" />
                        Cancelar
                      </>
                    ) : (
                      <>
                        <Edit2 className="w-4 h-4 mr-1" />
                        Editar
                      </>
                    )}
                  </Button>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    Nombre de la Organizacion
                  </label>
                  {editingOrg ? (
                    <Input
                      value={orgData.name || ''}
                      onChange={(e) => setOrgData({ ...orgData, name: e.target.value })}
                    />
                  ) : (
                    <p className="text-text-primary font-medium">{organization?.name}</p>
                  )}
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    RNC
                  </label>
                  <p className="text-text-primary">{organization?.rnc || 'No registrado'}</p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    <Mail className="w-4 h-4 inline mr-1" />
                    Email
                  </label>
                  {editingOrg ? (
                    <Input
                      type="email"
                      value={orgData.email || ''}
                      onChange={(e) => setOrgData({ ...orgData, email: e.target.value })}
                    />
                  ) : (
                    <p className="text-text-primary">{organization?.email || 'No registrado'}</p>
                  )}
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    <Phone className="w-4 h-4 inline mr-1" />
                    Telefono
                  </label>
                  {editingOrg ? (
                    <Input
                      value={orgData.phone || ''}
                      onChange={(e) => setOrgData({ ...orgData, phone: e.target.value })}
                    />
                  ) : (
                    <p className="text-text-primary">{organization?.phone || 'No registrado'}</p>
                  )}
                </div>

                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    <MapPin className="w-4 h-4 inline mr-1" />
                    Direccion
                  </label>
                  {editingOrg ? (
                    <Input
                      value={orgData.address || ''}
                      onChange={(e) => setOrgData({ ...orgData, address: e.target.value })}
                    />
                  ) : (
                    <p className="text-text-primary">{organization?.address || 'No registrada'}</p>
                  )}
                </div>
              </div>

              {editingOrg && (
                <div className="mt-6 flex justify-end">
                  <Button onClick={handleUpdateOrg}>
                    <Check className="w-4 h-4 mr-2" />
                    Guardar Cambios
                  </Button>
                </div>
              )}
            </Card>
          </motion.div>
        )}

        {activeTab === 'users' && (
          <motion.div
            key="users"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
          >
            <Card className="overflow-hidden">
              <div className="p-4 border-b border-border flex items-center justify-between">
                <h3 className="font-semibold text-text-primary">
                  Usuarios ({users.length} / {organization?.max_users || 5})
                </h3>
                {isAdmin && (
                  <Button size="sm" onClick={() => setShowInviteModal(true)}>
                    <UserPlus className="w-4 h-4 mr-2" />
                    Invitar Usuario
                  </Button>
                )}
              </div>

              <div className="divide-y divide-border">
                {users.map((u) => (
                  <div key={u.id} className="p-4 flex items-center justify-between hover:bg-bg-hover">
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 rounded-full bg-gradient-to-br from-info to-purple-500 flex items-center justify-center text-white font-bold">
                        {(u.full_name || u.username)[0].toUpperCase()}
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <p className="font-medium text-text-primary">{u.full_name || u.username}</p>
                          {u.id === user?.id && (
                            <span className="text-xs text-info">(Tu)</span>
                          )}
                        </div>
                        <p className="text-sm text-text-muted">{u.email}</p>
                      </div>
                    </div>

                    <div className="flex items-center gap-3">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${getRoleColor(u.role)}`}>
                        {getRoleLabel(u.role)}
                      </span>

                      {!u.is_active && (
                        <span className="px-2 py-1 rounded text-xs bg-danger/10 text-danger">
                          Inactivo
                        </span>
                      )}

                      {isAdmin && u.id !== user?.id && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleRemoveUser(u.id)}
                          className="text-danger hover:text-danger hover:bg-danger/10"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </motion.div>
        )}

        {activeTab === 'billing' && (
          <motion.div
            key="billing"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="grid grid-cols-1 md:grid-cols-2 gap-6"
          >
            <Card className="p-6">
              <h3 className="font-semibold text-text-primary mb-4">Plan Actual</h3>

              <div className="p-4 rounded-xl bg-gradient-to-br from-info/10 to-purple-500/10 border border-info/20 mb-4">
                <div className="flex items-center gap-3 mb-3">
                  <Crown className="w-6 h-6 text-warning" />
                  <span className="text-xl font-bold text-text-primary capitalize">
                    Plan {organization?.plan}
                  </span>
                </div>

                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-text-muted">Usuarios</span>
                    <span className="text-text-primary">{users.length} / {organization?.max_users}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-text-muted">Clientes</span>
                    <span className="text-text-primary">
                      {stats?.total_clients} / {organization?.max_clients || 'Ilimitado'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-text-muted">Credit Bureau</span>
                    <span className={organization?.credit_bureau_access ? 'text-success' : 'text-danger'}>
                      {organization?.credit_bureau_access ? 'Incluido' : 'No disponible'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-text-muted">Bot WhatsApp</span>
                    <span className={organization?.bot_enabled ? 'text-success' : 'text-text-muted'}>
                      {organization?.bot_enabled ? 'Activo' : 'Inactivo'}
                    </span>
                  </div>
                </div>
              </div>

              <Button variant="secondary" className="w-full">
                Actualizar Plan
              </Button>
            </Card>

            <Card className="p-6">
              <h3 className="font-semibold text-text-primary mb-4">Limites y Uso</h3>

              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-sm mb-2">
                    <span className="text-text-muted">Usuarios</span>
                    <span className="text-text-primary">{users.length} / {organization?.max_users}</span>
                  </div>
                  <div className="h-2 bg-bg-secondary rounded-full overflow-hidden">
                    <div
                      className="h-full bg-info rounded-full"
                      style={{ width: `${(users.length / (organization?.max_users || 5)) * 100}%` }}
                    />
                  </div>
                </div>

                {organization?.max_clients && (
                  <div>
                    <div className="flex justify-between text-sm mb-2">
                      <span className="text-text-muted">Clientes</span>
                      <span className="text-text-primary">{stats?.total_clients} / {organization?.max_clients}</span>
                    </div>
                    <div className="h-2 bg-bg-secondary rounded-full overflow-hidden">
                      <div
                        className="h-full bg-success rounded-full"
                        style={{ width: `${(stats?.total_clients / organization?.max_clients) * 100}%` }}
                      />
                    </div>
                  </div>
                )}

                <div className="p-4 rounded-lg bg-warning/10 border border-warning/20">
                  <div className="flex items-start gap-2">
                    <AlertTriangle className="w-5 h-5 text-warning flex-shrink-0" />
                    <div>
                      <p className="font-medium text-warning">Tip</p>
                      <p className="text-sm text-text-muted">
                        Actualiza tu plan para agregar mas usuarios y desbloquear funciones premium.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Invite Modal */}
      <AnimatePresence>
        {showInviteModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 flex items-center justify-center z-50"
            onClick={() => setShowInviteModal(false)}
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="bg-white rounded-xl p-6 w-full max-w-md shadow-xl"
              onClick={(e) => e.stopPropagation()}
            >
              <h3 className="text-lg font-semibold text-text-primary mb-4">
                Invitar Usuario
              </h3>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-1">
                    Nombre Completo
                  </label>
                  <Input
                    value={inviteData.full_name}
                    onChange={(e) => setInviteData({ ...inviteData, full_name: e.target.value })}
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-1">
                    Email *
                  </label>
                  <Input
                    type="email"
                    value={inviteData.email}
                    onChange={(e) => setInviteData({ ...inviteData, email: e.target.value })}
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-1">
                    Username *
                  </label>
                  <Input
                    value={inviteData.username}
                    onChange={(e) => setInviteData({ ...inviteData, username: e.target.value })}
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-1">
                    Password *
                  </label>
                  <Input
                    type="password"
                    value={inviteData.password}
                    onChange={(e) => setInviteData({ ...inviteData, password: e.target.value })}
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-text-secondary mb-1">
                    Rol
                  </label>
                  <select
                    className="w-full p-2 rounded-lg border border-border bg-white"
                    value={inviteData.role}
                    onChange={(e) => setInviteData({ ...inviteData, role: e.target.value })}
                  >
                    <option value="agent">Agente</option>
                    <option value="collector">Cobrador</option>
                    {user?.role === 'super_admin' && <option value="admin">Administrador</option>}
                  </select>
                </div>
              </div>

              <div className="mt-6 flex gap-3">
                <Button variant="ghost" className="flex-1" onClick={() => setShowInviteModal(false)}>
                  Cancelar
                </Button>
                <Button
                  className="flex-1"
                  onClick={handleInviteUser}
                  disabled={!inviteData.email || !inviteData.username || !inviteData.password}
                >
                  Invitar
                </Button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
