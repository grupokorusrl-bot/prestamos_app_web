import { cn } from '@/lib/utils'
import { motion } from 'framer-motion'

export function Card({
  className,
  children,
  hover = true,
  variant = 'default',
  delay = 0,
  ...props
}) {
  const variants = {
    default: '',
    premium: 'card-premium',
    glass: 'card-glass',
    elevated: 'shadow-elevated',
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{
        duration: 0.4,
        delay,
        ease: [0.16, 1, 0.3, 1]
      }}
      whileHover={hover ? {
        y: -4,
        transition: { duration: 0.25, ease: [0.16, 1, 0.3, 1] }
      } : undefined}
      className={cn(
        'bg-bg-card border border-border rounded-2xl p-6 transition-all duration-300',
        hover && 'hover:border-border-hover hover:shadow-elevated',
        variants[variant],
        className
      )}
      {...props}
    >
      {children}
    </motion.div>
  )
}

export function CardHeader({ className, children }) {
  return (
    <div className={cn('flex items-center justify-between mb-5', className)}>
      {children}
    </div>
  )
}

export function CardTitle({ className, children, icon: Icon }) {
  return (
    <h3 className={cn('flex items-center gap-2.5 text-lg font-semibold text-text-primary', className)}>
      {Icon && (
        <div className="p-2 rounded-xl bg-info/10">
          <Icon className="w-4 h-4 text-info" />
        </div>
      )}
      {children}
    </h3>
  )
}

export function CardDescription({ className, children }) {
  return (
    <p className={cn('text-sm text-text-secondary mt-1', className)}>
      {children}
    </p>
  )
}

export function CardContent({ className, children }) {
  return (
    <div className={cn('', className)}>
      {children}
    </div>
  )
}

export function CardFooter({ className, children }) {
  return (
    <div className={cn('flex items-center gap-3 mt-5 pt-5 border-t border-border', className)}>
      {children}
    </div>
  )
}

// Stat Card - specialized for metrics
export function StatCard({
  icon: Icon,
  label,
  value,
  change,
  changeType = 'neutral',
  color = 'info',
  delay = 0,
  onClick,
  className,
}) {
  const colorClasses = {
    info: 'text-info bg-info/10',
    success: 'text-success bg-success/10',
    warning: 'text-warning bg-warning/10',
    danger: 'text-danger bg-danger/10',
  }

  return (
    <motion.button
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay, ease: [0.16, 1, 0.3, 1] }}
      whileHover={{ y: -4, transition: { duration: 0.2 } }}
      whileTap={{ scale: 0.98 }}
      onClick={onClick}
      className={cn(
        'relative w-full bg-white border border-border rounded-2xl p-5 text-left overflow-hidden',
        'transition-all duration-300 hover:border-border-hover hover:shadow-elevated',
        'focus:outline-none focus-visible:ring-2 focus-visible:ring-info focus-visible:ring-offset-2',
        className
      )}
    >
      {/* Background glow */}
      <div className={cn(
        'absolute -top-8 -right-8 w-24 h-24 rounded-full opacity-20 blur-2xl',
        color === 'info' && 'bg-info',
        color === 'success' && 'bg-success',
        color === 'warning' && 'bg-warning',
        color === 'danger' && 'bg-danger',
      )} />

      <div className="relative">
        <div className="flex items-start justify-between mb-3">
          <div className={cn('p-2.5 rounded-xl', colorClasses[color])}>
            <Icon className="w-5 h-5" />
          </div>
          {change && (
            <span className={cn(
              'text-xs font-semibold px-2 py-0.5 rounded-full',
              changeType === 'positive' && 'text-success bg-success/10',
              changeType === 'negative' && 'text-danger bg-danger/10',
              changeType === 'neutral' && 'text-text-secondary bg-bg-secondary',
            )}>
              {change}
            </span>
          )}
        </div>

        <motion.p
          key={value}
          initial={{ scale: 1 }}
          animate={{ scale: [1, 1.05, 1] }}
          transition={{ duration: 0.3 }}
          className="text-2xl font-bold text-text-primary tracking-tight"
        >
          {value}
        </motion.p>
        <p className="text-sm text-text-secondary mt-1">{label}</p>
      </div>
    </motion.button>
  )
}
