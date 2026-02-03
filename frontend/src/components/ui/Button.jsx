import { forwardRef, useState, useCallback } from 'react'
import { cn } from '@/lib/utils'
import { Loader2 } from 'lucide-react'
import { motion } from 'framer-motion'

const Button = forwardRef(({
  className,
  variant = 'primary',
  size = 'default',
  isLoading = false,
  disabled,
  children,
  onClick,
  ...props
}, ref) => {
  const [ripples, setRipples] = useState([])

  const variants = {
    primary: 'text-white shadow-button bg-gradient-to-br from-info to-info-dark hover:from-info-dark hover:to-blue-700',
    secondary: 'bg-white border border-border text-text-primary hover:border-border-hover hover:bg-bg-hover shadow-soft',
    ghost: 'text-text-secondary hover:text-text-primary hover:bg-bg-hover',
    danger: 'text-white shadow-button bg-gradient-to-br from-danger to-danger-dark hover:from-danger-dark hover:to-red-700',
    success: 'text-white shadow-button bg-gradient-to-br from-success to-success-dark hover:from-success-dark hover:to-emerald-700',
    outline: 'bg-transparent border-2 border-info text-info hover:bg-info hover:text-white',
  }

  const sizes = {
    xs: 'px-2.5 py-1 text-xs',
    sm: 'px-3 py-1.5 text-sm',
    default: 'px-5 py-2.5',
    lg: 'px-7 py-3.5 text-lg',
    icon: 'p-2.5',
  }

  const handleClick = useCallback((e) => {
    if (disabled || isLoading) return

    // Create ripple effect
    const button = e.currentTarget
    const rect = button.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top

    const ripple = {
      id: Date.now(),
      x,
      y,
      size: Math.max(rect.width, rect.height) * 2,
    }

    setRipples(prev => [...prev, ripple])

    // Remove ripple after animation
    setTimeout(() => {
      setRipples(prev => prev.filter(r => r.id !== ripple.id))
    }, 600)

    onClick?.(e)
  }, [disabled, isLoading, onClick])

  return (
    <motion.button
      ref={ref}
      whileTap={{ scale: disabled || isLoading ? 1 : 0.97 }}
      transition={{ duration: 0.1 }}
      className={cn(
        'relative overflow-hidden rounded-xl font-semibold transition-all duration-250 flex items-center justify-center gap-2',
        'disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none',
        'focus:outline-none focus-visible:ring-2 focus-visible:ring-info focus-visible:ring-offset-2',
        variants[variant],
        sizes[size],
        className
      )}
      disabled={disabled || isLoading}
      onClick={handleClick}
      {...props}
    >
      {/* Ripple effects */}
      {ripples.map(ripple => (
        <span
          key={ripple.id}
          className="absolute rounded-full bg-white/30 animate-ripple pointer-events-none"
          style={{
            left: ripple.x - ripple.size / 2,
            top: ripple.y - ripple.size / 2,
            width: ripple.size,
            height: ripple.size,
          }}
        />
      ))}

      {/* Shine effect on hover */}
      <span className="absolute inset-0 opacity-0 hover:opacity-100 transition-opacity duration-500 pointer-events-none overflow-hidden">
        <span className="absolute inset-0 translate-x-[-100%] hover:translate-x-[100%] transition-transform duration-700 bg-gradient-to-r from-transparent via-white/10 to-transparent skew-x-12" />
      </span>

      {/* Content */}
      <span className="relative flex items-center gap-2">
        {isLoading ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="opacity-70">Cargando...</span>
          </>
        ) : children}
      </span>
    </motion.button>
  )
})

Button.displayName = 'Button'

export default Button
