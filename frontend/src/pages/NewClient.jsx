import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  User, CreditCard, Phone, MapPin, DollarSign,
  CheckCircle, XCircle, Loader2, ArrowLeft, Plus, Trash2, ChevronDown, Sparkles
} from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import Badge from '@/components/ui/Badge'
import PageTransition from '@/components/ui/PageTransition'
import { useToast } from '@/components/ui/Toast'
import { clientsApi, cedulaApi } from '@/lib/api'
import { formatCedula } from '@/lib/utils'

export default function NewClient() {
  const navigate = useNavigate()
  const toast = useToast()
  const [loading, setLoading] = useState(false)
  const [cedulaStatus, setCedulaStatus] = useState(null)
  const [cedulaData, setCedulaData] = useState(null)
  const [error, setError] = useState(null)
  const [showOptional, setShowOptional] = useState(false)

  const [formData, setFormData] = useState({
    cedula: '',
    nombre: '',
    apellido: '',
    telefono: '',
    direccion: '',
    telefono_alt: '',
    email: '',
    direccion_trabajo: '',
    ocupacion: '',
    ingreso_mensual: ''
  })

  const [references, setReferences] = useState([
    { nombre: '', telefono: '', relacion: 'familiar' },
    { nombre: '', telefono: '', relacion: 'familiar' }
  ])

  const handleCedulaChange = async (value) => {
    const cleanValue = value.replace(/\D/g, '')
    setFormData({ ...formData, cedula: cleanValue })
    setCedulaStatus(null)
    setCedulaData(null)

    if (cleanValue.length === 11) {
      setCedulaStatus('checking')
      try {
        const validateRes = await cedulaApi.validate(cleanValue)
        if (!validateRes.data.valid) {
          setCedulaStatus('invalid')
          return
        }
        setCedulaStatus('valid')

        try {
          const consultaRes = await cedulaApi.consultar(cleanValue)
          if (consultaRes.data.success) {
            setCedulaData(consultaRes.data)
            setCedulaStatus('verified')

            // Auto-fill nombre y apellido
            if (consultaRes.data.nombre) {
              const nombreCompleto = consultaRes.data.nombre.trim()
              const parts = nombreCompleto.split(' ')

              // Intentar separar nombre y apellido inteligentemente
              // Formato tipico: "NOMBRE NOMBRE APELLIDO APELLIDO"
              if (parts.length >= 4) {
                // Asumimos primeros 2 son nombres, ultimos 2 son apellidos
                setFormData(prev => ({
                  ...prev,
                  nombre: parts.slice(0, 2).join(' '),
                  apellido: parts.slice(2).join(' ')
                }))
              } else if (parts.length >= 2) {
                setFormData(prev => ({
                  ...prev,
                  nombre: parts[0],
                  apellido: parts.slice(1).join(' ')
                }))
              } else {
                setFormData(prev => ({
                  ...prev,
                  nombre: nombreCompleto
                }))
              }
            }
          } else {
            // API respondio pero sin exito
            console.log('DGII consulta sin exito:', consultaRes.data.error)
          }
        } catch (e) {
          // DGII failed but cedula is valid - mostrar en consola para debug
          console.log('Error consultando DGII:', e.response?.data || e.message)
        }
      } catch (e) {
        setCedulaStatus('invalid')
      }
    }
  }

  const updateReference = (index, field, value) => {
    const updated = [...references]
    updated[index][field] = value
    setReferences(updated)
  }

  const addReference = () => {
    setReferences([...references, { nombre: '', telefono: '', relacion: 'familiar' }])
  }

  const removeReference = (index) => {
    if (references.length > 2) {
      setReferences(references.filter((_, i) => i !== index))
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)

    if (cedulaStatus !== 'valid' && cedulaStatus !== 'verified') {
      setError('La cedula debe ser valida')
      return
    }

    const incompleteRefs = references.filter(r => !r.nombre.trim() || !r.telefono.trim())
    if (incompleteRefs.length > 0) {
      setError('Complete nombre y telefono de todas las referencias')
      return
    }

    setLoading(true)
    try {
      const payload = {
        ...formData,
        ingreso_mensual: parseFloat(formData.ingreso_mensual) || 0,
        references
      }

      const { data } = await clientsApi.create(payload)
      toast.success('Cliente creado', `${formData.nombre} ${formData.apellido} ha sido registrado`)
      navigate(`/clients/${data.id}`)
    } catch (error) {
      setError(error.response?.data?.detail || 'Error al crear cliente')
      toast.error('Error', error.response?.data?.detail || 'No se pudo crear el cliente')
    } finally {
      setLoading(false)
    }
  }

  const isValid = cedulaStatus === 'valid' || cedulaStatus === 'verified'

  return (
    <PageTransition>
      <div className="max-w-2xl mx-auto space-y-6">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, x: -10 }}
          animate={{ opacity: 1, x: 0 }}
          className="flex items-center gap-4"
        >
          <Button variant="ghost" onClick={() => navigate('/clients')}>
            <ArrowLeft className="w-4 h-4" />
          </Button>
          <div>
            <h2 className="text-2xl font-bold text-text-primary tracking-tight">Nuevo Cliente</h2>
            <p className="text-text-secondary">Datos basicos para registro</p>
          </div>
        </motion.div>

        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -10, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -10, scale: 0.95 }}
              className="p-4 bg-danger/5 border border-danger/20 rounded-2xl text-danger flex items-center gap-3"
            >
              <XCircle className="w-5 h-5 flex-shrink-0" />
              {error}
            </motion.div>
          )}
        </AnimatePresence>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Cedula */}
          <Card delay={0.1}>
            <CardContent className="pt-6">
              <div className="flex gap-4 items-end">
                <div className="flex-1">
                  <label className="block text-sm font-medium text-text-secondary mb-2">
                    Cedula *
                  </label>
                  <div className="relative">
                    <CreditCard className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-text-muted" />
                    <input
                      type="text"
                      className="input pl-12 text-xl font-mono tracking-wider"
                      placeholder="000-0000000-0"
                      value={formatCedula(formData.cedula)}
                      onChange={(e) => handleCedulaChange(e.target.value)}
                      maxLength={13}
                      required
                    />
                  </div>
                </div>
                <div className="pb-1">
                  <AnimatePresence mode="wait">
                    {cedulaStatus === 'checking' && (
                      <motion.div
                        key="checking"
                        initial={{ opacity: 0, scale: 0.8 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.8 }}
                      >
                        <Loader2 className="w-6 h-6 text-info animate-spin" />
                      </motion.div>
                    )}
                    {cedulaStatus === 'valid' && (
                      <motion.div
                        key="valid"
                        initial={{ opacity: 0, scale: 0.8 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.8 }}
                      >
                        <Badge variant="success" icon={CheckCircle}>Valida</Badge>
                      </motion.div>
                    )}
                    {cedulaStatus === 'verified' && (
                      <motion.div
                        key="verified"
                        initial={{ opacity: 0, scale: 0.8 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.8 }}
                      >
                        <Badge variant="success" icon={Sparkles}>DGII</Badge>
                      </motion.div>
                    )}
                    {cedulaStatus === 'invalid' && (
                      <motion.div
                        key="invalid"
                        initial={{ opacity: 0, scale: 0.8 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.8 }}
                      >
                        <Badge variant="danger" icon={XCircle}>Invalida</Badge>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>

              <AnimatePresence>
                {cedulaData && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    className="mt-4 p-4 bg-success/5 border border-success/20 rounded-2xl"
                  >
                    <div className="flex items-center gap-2 text-success mb-1">
                      <CheckCircle className="w-4 h-4" />
                      <span className="font-semibold">Verificado en DGII</span>
                    </div>
                    <p className="text-text-primary font-medium">{cedulaData.nombre}</p>
                    <p className="text-sm text-text-secondary">Estado: {cedulaData.estado}</p>
                  </motion.div>
                )}
              </AnimatePresence>
            </CardContent>
          </Card>

          {/* Essential Info */}
          <Card delay={0.2}>
            <CardHeader>
              <CardTitle icon={User}>Datos Esenciales</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <Input
                  label="Nombre *"
                  placeholder="Nombre"
                  value={formData.nombre}
                  onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                  required
                />
                <Input
                  label="Apellido *"
                  placeholder="Apellido"
                  value={formData.apellido}
                  onChange={(e) => setFormData({ ...formData, apellido: e.target.value })}
                  required
                />
              </div>

              <Input
                label="Telefono *"
                placeholder="809-000-0000"
                icon={Phone}
                value={formData.telefono}
                onChange={(e) => setFormData({ ...formData, telefono: e.target.value })}
                required
              />

              <Input
                label="Direccion *"
                placeholder="Calle, numero, sector, ciudad"
                icon={MapPin}
                value={formData.direccion}
                onChange={(e) => setFormData({ ...formData, direccion: e.target.value })}
                required
              />
            </CardContent>
          </Card>

          {/* Optional Fields */}
          <Card delay={0.3} hover={false}>
            <motion.button
              type="button"
              onClick={() => setShowOptional(!showOptional)}
              className="w-full p-5 flex items-center justify-between text-left group"
              whileTap={{ scale: 0.99 }}
            >
              <span className="font-semibold text-text-secondary group-hover:text-text-primary transition-colors">
                Datos Opcionales
              </span>
              <motion.div
                animate={{ rotate: showOptional ? 180 : 0 }}
                transition={{ duration: 0.2 }}
              >
                <ChevronDown className="w-5 h-5 text-text-muted" />
              </motion.div>
            </motion.button>

            <AnimatePresence>
              {showOptional && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: 'auto', opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
                >
                  <CardContent className="pt-0 space-y-4 border-t border-border">
                    <div className="grid grid-cols-2 gap-4 pt-4">
                      <Input
                        label="Telefono Alt."
                        placeholder="809-000-0000"
                        value={formData.telefono_alt}
                        onChange={(e) => setFormData({ ...formData, telefono_alt: e.target.value })}
                      />
                      <Input
                        label="Email"
                        type="email"
                        placeholder="correo@ejemplo.com"
                        value={formData.email}
                        onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <Input
                        label="Ocupacion"
                        placeholder="Ej: Comerciante"
                        value={formData.ocupacion}
                        onChange={(e) => setFormData({ ...formData, ocupacion: e.target.value })}
                      />
                      <Input
                        label="Ingreso Mensual"
                        type="number"
                        placeholder="0.00"
                        icon={DollarSign}
                        value={formData.ingreso_mensual}
                        onChange={(e) => setFormData({ ...formData, ingreso_mensual: e.target.value })}
                      />
                    </div>
                    <Input
                      label="Direccion de Trabajo"
                      placeholder="Direccion del trabajo"
                      value={formData.direccion_trabajo}
                      onChange={(e) => setFormData({ ...formData, direccion_trabajo: e.target.value })}
                    />
                  </CardContent>
                </motion.div>
              )}
            </AnimatePresence>
          </Card>

          {/* References */}
          <Card delay={0.4}>
            <CardHeader>
              <CardTitle>Referencias (min. 2)</CardTitle>
              <Button type="button" variant="ghost" size="sm" onClick={addReference}>
                <Plus className="w-4 h-4" />
              </Button>
            </CardHeader>
            <CardContent className="space-y-4">
              {references.map((ref, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="flex gap-3 items-start"
                >
                  <div className="flex-1 grid grid-cols-3 gap-3">
                    <input
                      className="input"
                      placeholder="Nombre"
                      value={ref.nombre}
                      onChange={(e) => updateReference(index, 'nombre', e.target.value)}
                      required
                    />
                    <input
                      className="input"
                      placeholder="Telefono"
                      value={ref.telefono}
                      onChange={(e) => updateReference(index, 'telefono', e.target.value)}
                      required
                    />
                    <select
                      className="input"
                      value={ref.relacion}
                      onChange={(e) => updateReference(index, 'relacion', e.target.value)}
                    >
                      <option value="familiar">Familiar</option>
                      <option value="amigo">Amigo</option>
                      <option value="vecino">Vecino</option>
                      <option value="trabajo">Trabajo</option>
                    </select>
                  </div>
                  {references.length > 2 && (
                    <motion.button
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      type="button"
                      onClick={() => removeReference(index)}
                      className="p-2.5 text-danger hover:bg-danger/10 rounded-xl transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </motion.button>
                  )}
                </motion.div>
              ))}
            </CardContent>
          </Card>

          {/* Submit */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="flex gap-3"
          >
            <Button type="button" variant="secondary" onClick={() => navigate('/clients')} className="flex-1">
              Cancelar
            </Button>
            <Button type="submit" isLoading={loading} disabled={!isValid} className="flex-1">
              <CheckCircle className="w-4 h-4" />
              Crear Cliente
            </Button>
          </motion.div>
        </form>
      </div>
    </PageTransition>
  )
}
