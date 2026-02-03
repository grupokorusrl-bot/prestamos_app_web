import { useState, useEffect, useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Search, Plus, User, Phone, MapPin, Shield,
  ChevronLeft, ChevronRight, X, SortAsc, SortDesc, ArrowUpRight, Wallet
} from 'lucide-react'
import { Card, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'
import PageTransition from '@/components/ui/PageTransition'
import { clientsApi } from '@/lib/api'
import { formatCedula, formatPhone, getScoreColor } from '@/lib/utils'

function useDebounce(value, delay) {
  const [debouncedValue, setDebouncedValue] = useState(value)

  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedValue(value)
    }, delay)

    return () => clearTimeout(handler)
  }, [value, delay])

  return debouncedValue
}

export default function Clients() {
  const navigate = useNavigate()
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [total, setTotal] = useState(0)
  const [perPage] = useState(20)
  const [orderBy, setOrderBy] = useState('nombre')
  const [orderDir, setOrderDir] = useState('asc')

  const debouncedSearch = useDebounce(search, 300)

  const fetchClients = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await clientsApi.search({
        q: debouncedSearch,
        page,
        per_page: perPage,
        order_by: orderBy,
        order_dir: orderDir
      })
      setClients(data.clients)
      setTotalPages(data.pages)
      setTotal(data.total)
    } catch (error) {
      console.error('Error fetching clients:', error)
    } finally {
      setLoading(false)
    }
  }, [debouncedSearch, page, perPage, orderBy, orderDir])

  useEffect(() => {
    fetchClients()
  }, [fetchClients])

  useEffect(() => {
    setPage(1)
  }, [debouncedSearch])

  const clearSearch = () => {
    setSearch('')
    setPage(1)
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
            <h2 className="text-3xl font-bold text-text-primary tracking-tight">Clientes</h2>
            <p className="text-text-secondary mt-1">
              {total > 0 ? `${total.toLocaleString()} cliente${total !== 1 ? 's' : ''}` : 'Gestiona tu cartera'}
            </p>
          </div>
          <Button onClick={() => navigate('/clients/new')}>
            <Plus className="w-4 h-4" />
            Nuevo Cliente
          </Button>
        </motion.div>

        {/* Search & Filters */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="bg-white border border-border rounded-2xl p-4 shadow-soft"
        >
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative group">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-text-muted group-focus-within:text-info transition-colors" />
              <input
                type="text"
                placeholder="Buscar por nombre, cedula o telefono..."
                className="input pl-12 pr-10"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              {search && (
                <motion.button
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  onClick={clearSearch}
                  className="absolute right-4 top-1/2 -translate-y-1/2 p-1 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors"
                >
                  <X className="w-4 h-4" />
                </motion.button>
              )}
            </div>

            <div className="flex gap-2">
              <select
                className="input w-auto min-w-[180px]"
                value={orderBy}
                onChange={(e) => setOrderBy(e.target.value)}
              >
                <option value="nombre">Ordenar por Nombre</option>
                <option value="fecha_registro">Fecha Registro</option>
                <option value="score_interno">Score</option>
              </select>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={() => setOrderDir(orderDir === 'asc' ? 'desc' : 'asc')}
                className="p-3 rounded-xl bg-bg-secondary border border-border hover:border-border-hover transition-all"
                title={orderDir === 'asc' ? 'Ascendente' : 'Descendente'}
              >
                {orderDir === 'asc' ? (
                  <SortAsc className="w-5 h-5 text-text-secondary" />
                ) : (
                  <SortDesc className="w-5 h-5 text-text-secondary" />
                )}
              </motion.button>
            </div>
          </div>
        </motion.div>

        {/* Clients Grid */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="h-52 skeleton rounded-2xl" />
            ))}
          </div>
        ) : clients.length === 0 ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-white border border-border rounded-2xl text-center py-16 px-6"
          >
            <div className="w-20 h-20 mx-auto mb-4 rounded-2xl bg-bg-secondary flex items-center justify-center">
              <User className="w-10 h-10 text-text-muted" />
            </div>
            {search ? (
              <>
                <p className="font-semibold text-text-primary text-lg">Sin resultados</p>
                <p className="text-text-secondary mt-1 mb-6">No se encontraron clientes para "{search}"</p>
                <Button variant="secondary" onClick={clearSearch}>
                  <X className="w-4 h-4" />
                  Limpiar busqueda
                </Button>
              </>
            ) : (
              <>
                <p className="font-semibold text-text-primary text-lg">No hay clientes</p>
                <p className="text-text-secondary mt-1 mb-6">Registra tu primer cliente para comenzar</p>
                <Button onClick={() => navigate('/clients/new')}>
                  <Plus className="w-4 h-4" />
                  Agregar cliente
                </Button>
              </>
            )}
          </motion.div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {clients.map((client, index) => (
                <motion.div
                  key={client.id}
                  initial={{ opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.03, duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
                >
                  <Link to={`/clients/${client.id}`}>
                    <motion.div
                      whileHover={{ y: -4 }}
                      className="bg-white border border-border rounded-2xl p-5 cursor-pointer group transition-all duration-300 hover:border-border-hover hover:shadow-elevated h-full"
                    >
                      <div className="flex items-start justify-between mb-4">
                        <div className="flex items-center gap-3">
                          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-bg-secondary to-bg-hover flex items-center justify-center border border-border">
                            <span className="text-lg font-bold text-text-secondary">
                              {client.nombre[0]}
                            </span>
                          </div>
                          <div>
                            <h3 className="font-semibold text-text-primary group-hover:text-info transition-colors">
                              {client.nombre} {client.apellido}
                            </h3>
                            <p className="text-sm text-text-muted font-mono">{formatCedula(client.cedula)}</p>
                          </div>
                        </div>
                        <ArrowUpRight className="w-4 h-4 text-text-muted opacity-0 group-hover:opacity-100 transition-opacity" />
                      </div>

                      <div className="space-y-2 text-sm mb-4">
                        <div className="flex items-center gap-2 text-text-secondary">
                          <Phone className="w-4 h-4 text-text-muted" />
                          {formatPhone(client.telefono)}
                        </div>
                        <div className="flex items-center gap-2 text-text-secondary">
                          <MapPin className="w-4 h-4 text-text-muted" />
                          <span className="truncate">{client.direccion}</span>
                        </div>
                      </div>

                      <div className="pt-4 border-t border-border/50 flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <Shield className="w-4 h-4 text-text-muted" />
                          <span className="text-sm font-medium text-text-secondary">Score</span>
                          <span className="text-sm font-bold text-text-primary">{client.score_interno}</span>
                        </div>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={(e) => {
                            e.preventDefault()
                            e.stopPropagation()
                            navigate(`/loans/new?client=${client.id}`)
                          }}
                          className="flex items-center gap-1.5 px-3 py-1.5 bg-info/10 hover:bg-info/20 text-info rounded-lg text-sm font-semibold transition-colors"
                        >
                          <Wallet className="w-4 h-4" />
                          Prestamo
                        </motion.button>
                      </div>
                    </motion.div>
                  </Link>
                </motion.div>
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.3 }}
                className="flex items-center justify-between bg-white border border-border rounded-2xl p-4"
              >
                <p className="text-sm text-text-secondary">
                  Mostrando <span className="font-semibold text-text-primary">{((page - 1) * perPage) + 1}</span> - <span className="font-semibold text-text-primary">{Math.min(page * perPage, total)}</span> de <span className="font-semibold text-text-primary">{total}</span>
                </p>
                <div className="flex items-center gap-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={page === 1}
                    onClick={() => setPage(p => Math.max(1, p - 1))}
                  >
                    <ChevronLeft className="w-4 h-4" />
                    Anterior
                  </Button>
                  <div className="flex items-center gap-1">
                    {[...Array(Math.min(5, totalPages))].map((_, i) => {
                      let pageNum
                      if (totalPages <= 5) {
                        pageNum = i + 1
                      } else if (page <= 3) {
                        pageNum = i + 1
                      } else if (page >= totalPages - 2) {
                        pageNum = totalPages - 4 + i
                      } else {
                        pageNum = page - 2 + i
                      }

                      return (
                        <motion.button
                          key={i}
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => setPage(pageNum)}
                          className={`w-9 h-9 rounded-xl text-sm font-semibold transition-all ${
                            page === pageNum
                              ? 'bg-info text-white shadow-glow'
                              : 'bg-bg-secondary text-text-secondary hover:text-text-primary'
                          }`}
                        >
                          {pageNum}
                        </motion.button>
                      )
                    })}
                  </div>
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={page === totalPages}
                    onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                  >
                    Siguiente
                    <ChevronRight className="w-4 h-4" />
                  </Button>
                </div>
              </motion.div>
            )}
          </>
        )}
      </div>
    </PageTransition>
  )
}
