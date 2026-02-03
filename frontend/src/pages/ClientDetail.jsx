import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  User, Phone, Mail, MapPin, Shield, Wallet, ArrowLeft,
  CreditCard, Upload, Trash2, Eye, X, Camera
} from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import { clientsApi, loansApi } from '@/lib/api'
import { formatCedula, formatPhone, formatCurrency, formatDate, getStatusColor, getScoreColor, getRiskColor } from '@/lib/utils'

export default function ClientDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [client, setClient] = useState(null)
  const [score, setScore] = useState(null)
  const [loans, setLoans] = useState([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState({ frente: false, reverso: false })
  const [photoPreview, setPhotoPreview] = useState(null)

  const frenteInputRef = useRef(null)
  const reversoInputRef = useRef(null)

  useEffect(() => {
    fetchData()
  }, [id])

  const fetchData = async () => {
    try {
      const [clientRes, scoreRes, loansRes] = await Promise.all([
        clientsApi.getOne(id),
        clientsApi.getScore(id),
        loansApi.getAll({ client_id: id })
      ])
      setClient(clientRes.data)
      setScore(scoreRes.data)
      setLoans(loansRes.data)
    } catch (error) {
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const handlePhotoUpload = async (side, file) => {
    if (!file) return

    setUploading(prev => ({ ...prev, [side]: true }))
    try {
      await clientsApi.uploadCedulaPhoto(id, side, file)
      // Refresh client data
      const { data } = await clientsApi.getOne(id)
      setClient(data)
    } catch (error) {
      alert('Error al subir la foto: ' + (error.response?.data?.detail || 'Error desconocido'))
    } finally {
      setUploading(prev => ({ ...prev, [side]: false }))
    }
  }

  const handleDeletePhoto = async (side) => {
    if (!confirm('¿Eliminar esta foto de cédula?')) return

    try {
      await clientsApi.deleteCedulaPhoto(id, side)
      const { data } = await clientsApi.getOne(id)
      setClient(data)
    } catch (error) {
      alert('Error al eliminar la foto')
    }
  }

  const openPhotoPreview = (side) => {
    const url = clientsApi.getCedulaPhotoUrl(id, side)
    setPhotoPreview({ side, url })
  }

  if (loading) return <div className="animate-pulse h-96 bg-bg-secondary rounded-xl" />
  if (!client) return <div className="text-center py-12 text-text-secondary">Cliente no encontrado</div>

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/clients')}>
          <ArrowLeft className="w-4 h-4" />
        </Button>
        <div className="flex-1">
          <h2 className="text-2xl font-bold text-text-primary">{client.nombre} {client.apellido}</h2>
          <p className="text-text-secondary">{formatCedula(client.cedula)}</p>
        </div>
        <Badge variant={client.cedula_verificada ? 'success' : 'warning'}>
          {client.cedula_verificada ? 'Verificado DGII' : 'Sin verificar'}
        </Badge>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Info */}
        <Card className="lg:col-span-2">
          <CardHeader><CardTitle>Información Personal</CardTitle></CardHeader>
          <CardContent className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-sm text-text-secondary">Teléfono</p>
              <p className="text-text-primary">{formatPhone(client.telefono)}</p>
            </div>
            <div>
              <p className="text-sm text-text-secondary">Email</p>
              <p className="text-text-primary">{client.email || '-'}</p>
            </div>
            <div className="col-span-2">
              <p className="text-sm text-text-secondary">Dirección</p>
              <p className="text-text-primary">{client.direccion}</p>
            </div>
            <div>
              <p className="text-sm text-text-secondary">Ocupación</p>
              <p className="text-text-primary">{client.ocupacion || '-'}</p>
            </div>
            <div>
              <p className="text-sm text-text-secondary">Ingreso</p>
              <p className="text-text-primary">{formatCurrency(client.ingreso_mensual)}</p>
            </div>
          </CardContent>
        </Card>

        {/* Score */}
        <Card>
          <CardHeader><CardTitle>Score Crediticio</CardTitle></CardHeader>
          <CardContent>
            <div className="text-center">
              <p className="text-5xl font-bold text-text-primary">{score?.score || client.score_interno}</p>
              <Badge variant={getRiskColor(score?.riesgo || client.nivel_riesgo)} className="mt-2">
                Riesgo {score?.riesgo || client.nivel_riesgo}
              </Badge>
            </div>
            <div className="mt-4 h-3 rounded-full bg-bg-secondary overflow-hidden">
              <div
                className={`h-full score-fill ${getScoreColor(score?.score || client.score_interno)}`}
                style={{ width: `${((score?.score || client.score_interno) - 300) / 5.5}%` }}
              />
            </div>
            {score?.recomendacion && (
              <p className="mt-4 text-sm text-text-secondary">{score.recomendacion.mensaje}</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Fotos de Cédula */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CreditCard className="w-5 h-5" />
            Fotos de Cédula
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Frente */}
            <div className="space-y-3">
              <p className="text-sm font-medium text-text-secondary">Frente</p>
              {client.cedula_foto_frente ? (
                <div className="relative group">
                  <img
                    src={clientsApi.getCedulaPhotoUrl(id, 'frente')}
                    alt="Cédula Frente"
                    className="w-full h-48 object-cover rounded-xl border border-border"
                  />
                  <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity rounded-xl flex items-center justify-center gap-2">
                    <button
                      onClick={() => openPhotoPreview('frente')}
                      className="p-2 bg-white rounded-lg hover:bg-gray-100"
                    >
                      <Eye className="w-5 h-5 text-gray-800" />
                    </button>
                    <button
                      onClick={() => handleDeletePhoto('frente')}
                      className="p-2 bg-danger rounded-lg hover:bg-danger/80"
                    >
                      <Trash2 className="w-5 h-5 text-white" />
                    </button>
                  </div>
                </div>
              ) : (
                <label className="flex flex-col items-center justify-center h-48 border-2 border-dashed border-border rounded-xl cursor-pointer hover:border-info hover:bg-info/5 transition-colors">
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    ref={frenteInputRef}
                    onChange={(e) => handlePhotoUpload('frente', e.target.files[0])}
                    disabled={uploading.frente}
                  />
                  {uploading.frente ? (
                    <div className="w-8 h-8 border-2 border-info border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <>
                      <Camera className="w-10 h-10 text-text-muted mb-2" />
                      <p className="text-sm text-text-secondary">Subir foto del frente</p>
                      <p className="text-xs text-text-muted mt-1">JPG, PNG o WEBP (máx 5MB)</p>
                    </>
                  )}
                </label>
              )}
            </div>

            {/* Reverso */}
            <div className="space-y-3">
              <p className="text-sm font-medium text-text-secondary">Reverso</p>
              {client.cedula_foto_reverso ? (
                <div className="relative group">
                  <img
                    src={clientsApi.getCedulaPhotoUrl(id, 'reverso')}
                    alt="Cédula Reverso"
                    className="w-full h-48 object-cover rounded-xl border border-border"
                  />
                  <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity rounded-xl flex items-center justify-center gap-2">
                    <button
                      onClick={() => openPhotoPreview('reverso')}
                      className="p-2 bg-white rounded-lg hover:bg-gray-100"
                    >
                      <Eye className="w-5 h-5 text-gray-800" />
                    </button>
                    <button
                      onClick={() => handleDeletePhoto('reverso')}
                      className="p-2 bg-danger rounded-lg hover:bg-danger/80"
                    >
                      <Trash2 className="w-5 h-5 text-white" />
                    </button>
                  </div>
                </div>
              ) : (
                <label className="flex flex-col items-center justify-center h-48 border-2 border-dashed border-border rounded-xl cursor-pointer hover:border-info hover:bg-info/5 transition-colors">
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    ref={reversoInputRef}
                    onChange={(e) => handlePhotoUpload('reverso', e.target.files[0])}
                    disabled={uploading.reverso}
                  />
                  {uploading.reverso ? (
                    <div className="w-8 h-8 border-2 border-info border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <>
                      <Camera className="w-10 h-10 text-text-muted mb-2" />
                      <p className="text-sm text-text-secondary">Subir foto del reverso</p>
                      <p className="text-xs text-text-muted mt-1">JPG, PNG o WEBP (máx 5MB)</p>
                    </>
                  )}
                </label>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Photo Preview Modal */}
      {photoPreview && (
        <div
          className="fixed inset-0 bg-black/80 z-50 flex items-center justify-center p-4"
          onClick={() => setPhotoPreview(null)}
        >
          <div className="relative max-w-4xl max-h-[90vh]">
            <button
              onClick={() => setPhotoPreview(null)}
              className="absolute -top-10 right-0 text-white hover:text-gray-300"
            >
              <X className="w-8 h-8" />
            </button>
            <img
              src={photoPreview.url}
              alt={`Cédula ${photoPreview.side}`}
              className="max-w-full max-h-[85vh] rounded-xl"
              onClick={(e) => e.stopPropagation()}
            />
          </div>
        </div>
      )}

      {/* References */}
      <Card>
        <CardHeader><CardTitle>Referencias ({client.references?.length || 0})</CardTitle></CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {client.references?.map((ref, i) => (
              <div key={i} className="p-4 bg-bg-secondary rounded-xl">
                <p className="font-medium text-text-primary">{ref.nombre}</p>
                <p className="text-sm text-text-secondary">{formatPhone(ref.telefono)} · {ref.relacion}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Loans */}
      <Card>
        <CardHeader>
          <CardTitle>Préstamos ({loans.length})</CardTitle>
          <Button size="sm" onClick={() => navigate(`/loans/new?client=${id}`)}>Nuevo Préstamo</Button>
        </CardHeader>
        <CardContent>
          {loans.length === 0 ? (
            <p className="text-text-secondary text-center py-8">Sin préstamos</p>
          ) : (
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 text-xs text-text-secondary uppercase">ID</th>
                  <th className="text-left py-3 text-xs text-text-secondary uppercase">Monto</th>
                  <th className="text-left py-3 text-xs text-text-secondary uppercase">Estado</th>
                  <th className="text-left py-3 text-xs text-text-secondary uppercase">Progreso</th>
                </tr>
              </thead>
              <tbody>
                {loans.map(loan => (
                  <tr
                    key={loan.id}
                    className="border-b border-border hover:bg-bg-hover cursor-pointer"
                    onClick={() => navigate(`/loans/${loan.id}`)}
                  >
                    <td className="py-3">#{loan.id}</td>
                    <td className="py-3">{formatCurrency(loan.monto)}</td>
                    <td className="py-3"><Badge variant={getStatusColor(loan.estado)}>{loan.estado}</Badge></td>
                    <td className="py-3">{loan.cuotas_pagadas}/{loan.periodos}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
