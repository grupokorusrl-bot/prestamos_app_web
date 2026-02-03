import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json'
  }
})

// Request interceptor - agrega el token a cada request
api.interceptors.request.use(
  (config) => {
    // Obtener token del localStorage
    try {
      const authData = localStorage.getItem('auth-storage')
      if (authData) {
        const { state } = JSON.parse(authData)
        if (state?.token) {
          config.headers.Authorization = `Bearer ${state.token}`
        }
      }
    } catch (e) {
      console.error('Error reading auth token:', e)
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor - maneja errores
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Log del error para debugging
    if (error.response?.status === 401) {
      console.warn('API 401 Error:', error.response?.data?.detail || 'Unauthorized')
      // NO redirigir automáticamente - dejar que el flujo de React maneje esto
      // Solo limpiar el storage si es claramente un token inválido
      const detail = error.response?.data?.detail || ''
      if (detail.includes('Could not validate') || detail.includes('expired')) {
        localStorage.removeItem('auth-storage')
        // Recargar la página para que React detecte el cambio
        window.location.reload()
      }
    }
    return Promise.reject(error)
  }
)

export default api

// API functions
export const authApi = {
  login: (username, password) => {
    const formData = new FormData()
    formData.append('username', username)
    formData.append('password', password)
    return api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  register: (data) => api.post('/auth/register', data),
  me: () => api.get('/auth/me')
}

export const clientsApi = {
  getAll: (params) => api.get('/clients', { params }),
  search: (params) => api.get('/clients/search', { params }),
  getOne: (id) => api.get(`/clients/${id}`),
  create: (data) => api.post('/clients', data),
  update: (id, data) => api.put(`/clients/${id}`, data),
  delete: (id) => api.delete(`/clients/${id}`),
  getScore: (id) => api.get(`/clients/${id}/score`),
  addReference: (id, data) => api.post(`/clients/${id}/references`, data),
  block: (id, motivo) => api.post(`/clients/${id}/block`, null, { params: { motivo } }),
  unblock: (id) => api.post(`/clients/${id}/unblock`),
  // Fotos de cédula
  uploadCedulaPhoto: (id, side, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/clients/${id}/cedula-foto/${side}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  getCedulaPhotoUrl: (id, side) => `/api/clients/${id}/cedula-foto/${side}`,
  deleteCedulaPhoto: (id, side) => api.delete(`/clients/${id}/cedula-foto/${side}`)
}

export const cedulaApi = {
  validate: (cedula) => api.post('/cedula/validate', { cedula }),
  consultar: (cedula) => api.post('/cedula/consultar', { cedula }),
  getInfo: (cedula) => api.get(`/cedula/info/${cedula}`),
  format: (cedula) => api.get(`/cedula/format/${cedula}`)
}

export const loansApi = {
  calculate: (data) => api.post('/loans/calculate', data),
  create: (data) => api.post('/loans', data),
  getAll: (params) => api.get('/loans', { params }),
  getActive: () => api.get('/loans/active'),
  getOverdue: () => api.get('/loans/overdue'),
  getForCollection: () => api.get('/loans/collection'),
  getOne: (id) => api.get(`/loans/${id}`),
  getMora: (id) => api.get(`/loans/${id}/mora`),
  applyMora: (id) => api.post(`/loans/${id}/apply-mora`),
  updateStatus: (id, status) => api.put(`/loans/${id}/status`, null, { params: { status } })
}

export const paymentsApi = {
  register: (data) => api.post('/payments', data),
  getByLoan: (loanId) => api.get(`/payments/loan/${loanId}`),
  getSchedule: (loanId) => api.get(`/payments/schedule/${loanId}`),
  getToday: () => api.get('/payments/today'),
  getDueToday: () => api.get('/payments/due-today'),
  getOverdue: () => api.get('/payments/overdue')
}

export const cryptoApi = {
  getPrices: () => api.get('/crypto/prices'),
  quote: (data) => api.post('/crypto/quote', data),
  saveQuote: (data) => api.post('/crypto/quote/save', data),
  getHistory: (params) => api.get('/crypto/history', { params }),
  getSummary: () => api.get('/crypto/summary'),
  confirm: (id) => api.post(`/crypto/confirm/${id}`)
}

export const whatsappApi = {
  send: (data) => api.post('/whatsapp/send', data),
  getQueue: () => api.get('/whatsapp/queue'),
  getQueueStats: () => api.get('/whatsapp/queue/stats'),
  takeCase: (ticketId) => api.post('/whatsapp/queue/take', { ticket_id: ticketId }),
  closeCase: (ticketId, resolution) => api.post('/whatsapp/queue/close', { ticket_id: ticketId, resolution }),
  reply: (ticketId, message) => api.post('/whatsapp/reply', { ticket_id: ticketId, message }),
  getConversation: (clientId) => api.get(`/whatsapp/conversation/${clientId}`),
  getMessagesToday: () => api.get('/whatsapp/messages/today')
}

export const reportsApi = {
  getDashboard: () => api.get('/reports/dashboard'),
  getLoansSummary: () => api.get('/reports/loans-summary'),
  getMoraReport: () => api.get('/reports/mora-report'),
  getEarnings: () => api.get('/reports/earnings'),
  getCollectionPerformance: () => api.get('/reports/collection-performance'),
  getClientScores: () => api.get('/reports/client-scores'),
  getAttentionStats: () => api.get('/reports/attention-stats'),
  getSupervisorDashboard: () => api.get('/reports/supervisor-dashboard'),
  downloadDailyCloseCsv: (date) => api.get('/reports/daily-close-csv', { params: { on_date: date }, responseType: 'blob' })
}

export const exchangeApi = {
  getRates: () => api.get('/exchange/rates'),
  calculate: (data) => api.post('/exchange/calculate', data),
  saveTransaction: (data) => api.post('/exchange/transaction', data),
  getToday: () => api.get('/exchange/today'),
  getHistory: (params) => api.get('/exchange/history', { params }),
  getWeeklyStats: () => api.get('/exchange/weekly-stats'),
  getConfig: () => api.get('/exchange/config'),
  updateConfig: (data) => api.put('/exchange/config', data),
  profitCalculator: (volumen) => api.get('/exchange/profit-calculator', { params: { volumen_diario_usd: volumen } })
}

// Credit Bureau API
export const creditBureauApi = {
  lookup: (cedula) => api.post('/credit-bureau/lookup', { cedula }),
  preQualify: (cedula) => api.post('/credit-bureau/pre-qualify', { cedula }),
  calculateApproval: (data) => api.post('/credit-bureau/calculate-approval', data),
  getQueryHistory: (limit = 50) => api.get('/credit-bureau/query-history', { params: { limit } }),
  getStats: () => api.get('/credit-bureau/stats'),
  getRiskDistribution: () => api.get('/credit-bureau/risk-distribution')
}

// WhatsApp Bot API
export const whatsappBotApi = {
  getSessions: (status, limit = 50) => api.get('/whatsapp-bot/sessions', { params: { status, limit } }),
  getSessionDetail: (sessionId) => api.get(`/whatsapp-bot/sessions/${sessionId}`),
  getOcrResults: (successOnly = false, limit = 50) => api.get('/whatsapp-bot/ocr-results', { params: { success_only: successOnly, limit } }),
  getStats: () => api.get('/whatsapp-bot/stats'),
  getConfig: () => api.get('/whatsapp-bot/config'),
  updateConfig: (data) => api.put('/whatsapp-bot/config', data),
  sendTestMessage: (phone, message) => api.post('/whatsapp-bot/test-message', null, { params: { phone, message } })
}

// Receipts API
export const receiptsApi = {
  deliveries: (params) => api.get('/receipts/deliveries', { params })
}

// Organizations API
export const organizationsApi = {
  getCurrent: () => api.get('/organizations/current'),
  updateCurrent: (data) => api.put('/organizations/current', data),
  getStats: () => api.get('/organizations/stats'),
  getUsers: () => api.get('/organizations/users'),
  inviteUser: (data) => api.post('/organizations/users', data),
  updateUser: (userId, data) => api.put(`/organizations/users/${userId}`, null, { params: data }),
  removeUser: (userId) => api.delete(`/organizations/users/${userId}`),
  // Super admin only
  create: (data) => api.post('/organizations', data),
  getAll: () => api.get('/organizations/all'),
  updatePlan: (orgId, data) => api.put(`/organizations/${orgId}/plan`, null, { params: data })
}

// Routes API
export const routesApi = {
  myClients: () => api.get('/routes/my-clients'),
  logContact: (data) => api.post('/routes/contact-log', data),
  getTodayLogs: () => api.get('/routes/contact-log/today'),
  assign: (data) => api.post('/routes/assign', data),
  unassign: (data) => api.post('/routes/unassign', data)
}

// Batches API
export const batchesApi = {
  start: (data) => api.post('/batches/start', data),
  assignRoute: (data) => api.post('/batches/assign-route', data),
  close: (data) => api.post('/batches/close', data),
  approve: (batchId) => api.post(`/batches/${batchId}/approve`),
  confirmHandoff: (batchId, data) => api.post(`/batches/${batchId}/handoff/confirm`, data),
  overrideHandoff: (batchId, data) => api.post(`/batches/${batchId}/handoff/override`, data),
  officeClose: (data) => api.post('/batches/office-close', data),
  driverToday: () => api.get('/batches/driver-today'),
  ruteroToday: () => api.get('/batches/rutero-today'),
  day: (params) => api.get('/batches/day', { params })
}

// Expenses API
export const expensesApi = {
  create: (data) => api.post('/expenses', data),
  mine: () => api.get('/expenses/mine'),
  pending: () => api.get('/expenses/pending'),
  approve: (id) => api.post(`/expenses/${id}/approve`),
  reject: (id, data) => api.post(`/expenses/${id}/reject`, data),
  uploadReceipt: (id, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/expenses/${id}/receipt`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  }
}

// Invoices API
export const invoicesApi = {
  create: (data) => api.post('/invoices', data),
  list: (params) => api.get('/invoices', { params }),
  getOne: (id) => api.get(`/invoices/${id}`),
  markPaid: (id) => api.post(`/invoices/${id}/mark-paid`),
  void: (id, data) => api.post(`/invoices/${id}/void`, data)
}

// Lottery POS API
export const lotteryApi = {
  create: (data) => api.post('/lottery-sales', data),
  list: (params) => api.get('/lottery-sales', { params }),
  void: (id, data) => api.post(`/lottery-sales/${id}/void`, data)
}

// Loan Requests API
export const loanRequestsApi = {
  getLink: () => api.get('/loan-requests/link'),
  createLink: (data) => api.post('/loan-requests/link', data),
  list: (params) => api.get('/loan-requests', { params }),
  updateStatus: (id, data) => api.put(`/loan-requests/${id}/status`, data),
  publicCheck: (token) => api.get(`/public/loan-request/${token}`),
  publicSubmit: (token, data) => api.post(`/public/loan-request/${token}`, data)
}

// Reconciliation API
export const reconciliationApi = {
  create: (data) => api.post('/reconciliation', data),
  list: () => api.get('/reconciliation'),
  close: (id) => api.put(`/reconciliation/${id}/close`)
}
