import { forwardRef, useState } from 'react'
import { cn } from '@/lib/utils'
import { motion, AnimatePresence } from 'framer-motion'
import { AlertCircle, CheckCircle, Eye, EyeOff } from 'lucide-react'

const Input = forwardRef(({
  className,
  type = 'text',
  label,
  error,
  success,
  hint,
  icon: Icon,
  rightIcon: RightIcon,
  floating = false,
  ...props
}, ref) => {
  const [focused, setFocused] = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  const isPassword = type === 'password'
  const inputType = isPassword && showPassword ? 'text' : type

  const hasValue = props.value !== undefined && props.value !== ''

  if (floating) {
    return (
      <div className="relative">
        <input
          ref={ref}
          type={inputType}
          className={cn(
            'peer w-full px-4 pt-6 pb-2 bg-white border border-border rounded-xl text-text-primary',
            'transition-all duration-250',
            'placeholder-transparent',
            'hover:border-border-hover',
            'focus:outline-none focus:border-info focus:ring-2 focus:ring-info/10',
            Icon && 'pl-12',
            (RightIcon || isPassword) && 'pr-12',
            error && 'border-danger focus:border-danger focus:ring-danger/10',
            success && 'border-success focus:border-success focus:ring-success/10',
            className
          )}
          placeholder={label}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          {...props}
        />
        {Icon && (
          <div className={cn(
            'absolute left-4 top-1/2 -translate-y-1/2 transition-colors duration-200',
            focused ? 'text-info' : 'text-text-muted'
          )}>
            <Icon className="w-5 h-5" />
          </div>
        )}
        <label
          className={cn(
            'absolute left-4 transition-all duration-200 pointer-events-none text-text-muted',
            Icon && 'left-12',
            (focused || hasValue)
              ? 'top-2 text-xs font-medium text-info'
              : 'top-1/2 -translate-y-1/2'
          )}
        >
          {label}
        </label>
        {isPassword && (
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-4 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-primary transition-colors"
          >
            {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
          </button>
        )}
        <AnimatePresence>
          {error && (
            <motion.p
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              className="mt-1.5 text-sm text-danger flex items-center gap-1"
            >
              <AlertCircle className="w-3.5 h-3.5" />
              {error}
            </motion.p>
          )}
        </AnimatePresence>
      </div>
    )
  }

  return (
    <div className="w-full">
      {label && (
        <label className={cn(
          'block text-sm font-medium mb-2 transition-colors duration-200',
          focused ? 'text-info' : 'text-text-secondary'
        )}>
          {label}
        </label>
      )}
      <div className="relative group">
        {Icon && (
          <div className={cn(
            'absolute left-4 top-1/2 -translate-y-1/2 transition-colors duration-200',
            focused ? 'text-info' : 'text-text-muted',
            'group-hover:text-text-secondary'
          )}>
            <Icon className="w-5 h-5" />
          </div>
        )}
        <input
          ref={ref}
          type={inputType}
          className={cn(
            'w-full px-4 py-3 bg-white border border-border rounded-xl text-text-primary placeholder-text-muted',
            'transition-all duration-250',
            'hover:border-border-hover',
            'focus:outline-none focus:border-info focus:ring-2 focus:ring-info/10',
            Icon && 'pl-12',
            (RightIcon || isPassword || success) && 'pr-12',
            error && 'border-danger focus:border-danger focus:ring-danger/10 bg-danger/5',
            success && 'border-success focus:border-success focus:ring-success/10',
            className
          )}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          {...props}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-4 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-primary transition-colors"
          >
            {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
          </button>
        )}
        {success && !isPassword && (
          <div className="absolute right-4 top-1/2 -translate-y-1/2 text-success">
            <CheckCircle className="w-5 h-5" />
          </div>
        )}
        {RightIcon && !isPassword && !success && (
          <div className="absolute right-4 top-1/2 -translate-y-1/2 text-text-muted">
            <RightIcon className="w-5 h-5" />
          </div>
        )}
      </div>

      <AnimatePresence>
        {error && (
          <motion.p
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            className="mt-1.5 text-sm text-danger flex items-center gap-1"
          >
            <AlertCircle className="w-3.5 h-3.5" />
            {error}
          </motion.p>
        )}
        {hint && !error && (
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="mt-1.5 text-sm text-text-muted"
          >
            {hint}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  )
})

Input.displayName = 'Input'

export default Input
