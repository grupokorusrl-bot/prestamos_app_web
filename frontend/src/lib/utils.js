import { clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(amount, currency = 'DOP') {
  return new Intl.NumberFormat('es-DO', {
    style: 'currency',
    currency: currency,
    minimumFractionDigits: 2
  }).format(amount)
}

export function formatNumber(num) {
  return new Intl.NumberFormat('es-DO').format(num)
}

export function formatDate(date, options = {}) {
  const defaultOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  }
  return new Date(date).toLocaleDateString('es-DO', { ...defaultOptions, ...options })
}

export function formatDateTime(date) {
  return new Date(date).toLocaleString('es-DO', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

export function formatPhone(phone) {
  const digits = phone.replace(/\D/g, '')
  if (digits.length === 10) {
    return `${digits.slice(0, 3)}-${digits.slice(3, 6)}-${digits.slice(6)}`
  }
  return phone
}

export function formatCedula(cedula) {
  const digits = cedula.replace(/\D/g, '')
  if (digits.length === 11) {
    return `${digits.slice(0, 3)}-${digits.slice(3, 10)}-${digits.slice(10)}`
  }
  return cedula
}

export function getStatusColor(status) {
  const colors = {
    activo: 'success',
    pagado: 'success',
    pendiente: 'warning',
    atrasado: 'warning',
    vencido: 'danger',
    en_cobro: 'danger',
    cancelado: 'default',
    cerrada: 'default'
  }
  return colors[status] || 'default'
}

export function getStatusLabel(status) {
  const labels = {
    activo: 'Activo',
    pagado: 'Pagado',
    pendiente: 'Pendiente',
    atrasado: 'Atrasado',
    vencido: 'Vencido',
    en_cobro: 'En Cobro',
    cancelado: 'Cancelado',
    cerrada: 'Cerrada',
    bot: 'Bot',
    esperando_humano: 'En Cola',
    con_humano: 'En Atención'
  }
  return labels[status] || status
}

export function getRiskColor(risk) {
  const colors = {
    bajo: 'success',
    medio: 'warning',
    alto: 'danger'
  }
  return colors[risk] || 'default'
}

export function getScoreColor(score) {
  if (score >= 700) return 'high'
  if (score >= 550) return 'medium'
  return 'low'
}

export function calculateDaysOverdue(dueDate) {
  const today = new Date()
  const due = new Date(dueDate)
  const diff = Math.floor((today - due) / (1000 * 60 * 60 * 24))
  return diff > 0 ? diff : 0
}

export function truncateText(text, maxLength = 50) {
  if (text.length <= maxLength) return text
  return text.slice(0, maxLength) + '...'
}

export function debounce(func, wait) {
  let timeout
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout)
      func(...args)
    }
    clearTimeout(timeout)
    timeout = setTimeout(later, wait)
  }
}

export function generateId() {
  return Math.random().toString(36).substring(2) + Date.now().toString(36)
}
