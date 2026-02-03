import { cn } from '@/lib/utils'
import { motion } from 'framer-motion'

const variants = {
  default: 'bg-bg-secondary text-text-secondary',
  success: 'bg-gradient-to-r from-success/10 to-success-light/10 text-emerald-700 border border-success/20',
  warning: 'bg-gradient-to-r from-warning/10 to-warning-light/10 text-amber-700 border border-warning/20',
  danger: 'bg-gradient-to-r from-danger/10 to-danger-light/10 text-red-700 border border-danger/20',
  info: 'bg-gradient-to-r from-info/10 to-info-light/10 text-blue-700 border border-info/20',
  premium: 'bg-gradient-to-r from-info to-purple-500 text-white shadow-glow',
}

const sizes = {
  sm: 'px-2 py-0.5 text-[10px]',
  default: 'px-2.5 py-1 text-xs',
  lg: 'px-3 py-1.5 text-sm',
}

export default function Badge({
  variant = 'default',
  size = 'default',
  pulse = false,
  dot = false,
  icon: Icon,
  className,
  children,
}) {
  return (
    <motion.span
      initial={{ scale: 0.9, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
      className={cn(
        'relative inline-flex items-center gap-1.5 rounded-full font-semibold tracking-wide',
        variants[variant],
        sizes[size],
        pulse && 'animate-pulse-slow',
        className
      )}
    >
      {dot && (
        <span className={cn(
          'w-1.5 h-1.5 rounded-full',
          variant === 'success' && 'bg-success',
          variant === 'warning' && 'bg-warning',
          variant === 'danger' && 'bg-danger',
          variant === 'info' && 'bg-info',
          variant === 'default' && 'bg-text-muted',
        )} />
      )}
      {Icon && <Icon className="w-3 h-3" />}
      {children}
    </motion.span>
  )
}

// Animated counter badge
export function CountBadge({ count, variant = 'danger', className }) {
  return (
    <motion.span
      key={count}
      initial={{ scale: 0 }}
      animate={{ scale: 1 }}
      transition={{ type: 'spring', stiffness: 500, damping: 20 }}
      className={cn(
        'inline-flex items-center justify-center min-w-[20px] h-5 px-1.5 rounded-full text-xs font-bold',
        variant === 'danger' && 'bg-danger text-white',
        variant === 'info' && 'bg-info text-white',
        variant === 'success' && 'bg-success text-white',
        className
      )}
    >
      {count > 99 ? '99+' : count}
    </motion.span>
  )
}
