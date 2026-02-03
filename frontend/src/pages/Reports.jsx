import { useState, useEffect } from 'react'
import { BarChart3, DollarSign, AlertTriangle, TrendingUp, Users, Percent, Download } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import Badge from '@/components/ui/Badge'
import { reportsApi } from '@/lib/api'
import { formatCurrency, formatNumber } from '@/lib/utils'
import { PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts'
import Button from '@/components/ui/Button'
import useAuthStore from '@/store/authStore'

const COLORS = ['#22c55e', '#f59e0b', '#ef4444', '#3b82f6', '#888']

export default function Reports() {
  const [loansSummary, setLoansSummary] = useState(null)
  const [moraReport, setMoraReport] = useState(null)
  const [earnings, setEarnings] = useState(null)
  const [performance, setPerformance] = useState(null)
  const [scores, setScores] = useState(null)
  const [loading, setLoading] = useState(true)
  const user = useAuthStore((state) => state.user)
  const canDownload = ['supervisor', 'admin', 'super_admin'].includes(user?.role)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const [loansRes, moraRes, earningsRes, perfRes, scoresRes] = await Promise.all([
        reportsApi.getLoansSummary(),
        reportsApi.getMoraReport(),
        reportsApi.getEarnings(),
        reportsApi.getCollectionPerformance(),
        reportsApi.getClientScores()
      ])
      setLoansSummary(loansRes.data)
      setMoraReport(moraRes.data)
      setEarnings(earningsRes.data)
      setPerformance(perfRes.data)
      setScores(scoresRes.data)
    } catch (e) {} finally { setLoading(false) }
  }

  if (loading) return <div className="grid grid-cols-2 gap-6">{[...Array(4)].map((_, i) => <div key={i} className="h-64 bg-bg-secondary rounded-xl animate-pulse" />)}</div>

  const statusChartData = loansSummary?.por_estado?.map(s => ({
    name: s.estado,
    value: s.cantidad,
    monto: s.monto
  })) || []

  const scoreChartData = scores ? Object.entries(scores.distribucion).map(([name, value]) => ({
    name, value
  })) : []

  const downloadCsv = async () => {
    try {
      const today = new Date().toISOString().slice(0, 10)
      const res = await reportsApi.downloadDailyCloseCsv(today)
      const blob = new Blob([res.data], { type: 'text/csv' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `daily_close_${today}.csv`
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(url)
    } catch (e) {}
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-text-primary">Reportes</h2>
        {canDownload && (
          <Button onClick={downloadCsv} variant="secondary">
            <Download className="w-4 h-4" />
            Descargar cierre diario
          </Button>
        )}
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-xl bg-success/10"><DollarSign className="w-6 h-6 text-success" /></div>
              <div>
                <p className="text-sm text-text-secondary">Ganancias Totales</p>
                <p className="text-xl font-bold text-text-primary">{formatCurrency(earnings?.totales?.total || 0)}</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-xl bg-danger/10"><AlertTriangle className="w-6 h-6 text-danger" /></div>
              <div>
                <p className="text-sm text-text-secondary">Mora Pendiente</p>
                <p className="text-xl font-bold text-text-primary">{formatCurrency(moraReport?.mora_pendiente_total || 0)}</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-xl bg-info/10"><Percent className="w-6 h-6 text-info" /></div>
              <div>
                <p className="text-sm text-text-secondary">Tasa Recuperación</p>
                <p className="text-xl font-bold text-text-primary">{performance?.tasa_recuperacion || 0}%</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-xl bg-warning/10"><Users className="w-6 h-6 text-warning" /></div>
              <div>
                <p className="text-sm text-text-secondary">Score Promedio</p>
                <p className="text-xl font-bold text-text-primary">{Math.round(scores?.promedio || 0)}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Loans by Status */}
        <Card>
          <CardHeader><CardTitle>Préstamos por Estado</CardTitle></CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusChartData}
                    cx="50%" cy="50%"
                    innerRadius={60} outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {statusChartData.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#fff', border: '1px solid rgba(0,0,0,0.08)', borderRadius: '8px' }}
                    formatter={(value, name, props) => [value, props.payload.name]}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap justify-center gap-4 mt-4">
              {statusChartData.map((item, i) => (
                <div key={item.name} className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full" style={{ backgroundColor: COLORS[i] }} />
                  <span className="text-sm text-text-secondary capitalize">{item.name}: {item.value}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Score Distribution */}
        <Card>
          <CardHeader><CardTitle>Distribución de Scores</CardTitle></CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={scoreChartData}>
                  <XAxis dataKey="name" stroke="#64748b" fontSize={12} />
                  <YAxis stroke="#64748b" fontSize={12} />
                  <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid rgba(0,0,0,0.08)', borderRadius: '8px' }} />
                  <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Earnings Breakdown */}
        <Card>
          <CardHeader><CardTitle>Desglose de Ganancias</CardTitle></CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center p-4 bg-bg-secondary rounded-xl">
                <span className="text-text-secondary">Intereses Cobrados</span>
                <span className="text-xl font-bold text-text-primary">{formatCurrency(earnings?.totales?.intereses || 0)}</span>
              </div>
              <div className="flex justify-between items-center p-4 bg-bg-secondary rounded-xl">
                <span className="text-text-secondary">Mora Cobrada</span>
                <span className="text-xl font-bold text-text-primary">{formatCurrency(earnings?.totales?.mora || 0)}</span>
              </div>
              <div className="flex justify-between items-center p-4 bg-bg-secondary rounded-xl">
                <span className="text-text-secondary">Comisiones Crypto</span>
                <span className="text-xl font-bold text-text-primary">{formatCurrency(earnings?.totales?.crypto || 0)}</span>
              </div>
              <div className="flex justify-between items-center p-4 bg-bg-secondary rounded-xl">
                <span className="text-text-secondary">Cambio de Divisas</span>
                <span className="text-xl font-bold text-text-primary">{formatCurrency(earnings?.totales?.exchange || 0)}</span>
              </div>
              <div className="flex justify-between items-center p-4 bg-success/10 border border-success/20 rounded-xl">
                <span className="text-success font-medium">Total</span>
                <span className="text-2xl font-bold text-success">{formatCurrency(earnings?.totales?.total || 0)}</span>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Collection Performance */}
        <Card>
          <CardHeader><CardTitle>Rendimiento de Cobranza (30 días)</CardTitle></CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">Cuotas Vencidas</span>
                <span className="text-text-primary font-medium">{performance?.cuotas_vencidas || 0}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">Pagadas a Tiempo</span>
                <Badge variant="success">{performance?.pagadas_a_tiempo || 0}</Badge>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">Pagadas con Atraso</span>
                <Badge variant="warning">{performance?.pagadas_con_atraso || 0}</Badge>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-text-secondary">No Pagadas</span>
                <Badge variant="danger">{performance?.no_pagadas || 0}</Badge>
              </div>
              <div className="mt-4 p-4 bg-bg-secondary rounded-xl">
                <div className="flex justify-between items-center">
                  <span className="text-text-primary font-medium">Tasa de Recuperación</span>
                  <span className="text-2xl font-bold text-success">{performance?.tasa_recuperacion || 0}%</span>
                </div>
                <div className="mt-2 h-3 bg-bg-primary rounded-full overflow-hidden">
                  <div className="h-full bg-success" style={{ width: `${performance?.tasa_recuperacion || 0}%` }} />
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Mora Details */}
      <Card>
        <CardHeader>
          <CardTitle className="text-danger">Préstamos con Mora ({moraReport?.prestamos_con_mora || 0})</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {moraReport?.detalle?.length === 0 ? (
            <p className="p-6 text-text-secondary text-center">No hay préstamos con mora</p>
          ) : (
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Préstamo</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Cliente</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Teléfono</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Monto</th>
                  <th className="text-left p-4 text-xs text-text-secondary uppercase">Mora Pendiente</th>
                </tr>
              </thead>
              <tbody>
                {moraReport?.detalle?.map(item => (
                  <tr key={item.loan_id} className="border-b border-border hover:bg-bg-hover">
                    <td className="p-4">#{item.loan_id}</td>
                    <td className="p-4">{item.cliente}</td>
                    <td className="p-4">{item.telefono}</td>
                    <td className="p-4">{formatCurrency(item.monto_prestamo)}</td>
                    <td className="p-4 text-danger font-medium">{formatCurrency(item.mora_pendiente)}</td>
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
