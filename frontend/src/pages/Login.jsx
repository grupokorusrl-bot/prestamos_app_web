import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Wallet, Mail, Lock, ArrowRight, Sparkles, Shield, TrendingUp, Users } from 'lucide-react'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import useAuthStore from '@/store/authStore'

const features = [
  { icon: Users, text: 'Gestion de Clientes' },
  { icon: TrendingUp, text: 'Analisis de Riesgo' },
  { icon: Shield, text: 'Datos Seguros' },
]

export default function Login() {
  const navigate = useNavigate()
  const { login, isLoading, error } = useAuthStore()
  const [formData, setFormData] = useState({
    username: '',
    password: ''
  })

  const handleSubmit = async (e) => {
    e.preventDefault()
    const result = await login(formData.username, formData.password)
    if (result.success) {
      navigate('/dashboard')
    }
  }

  return (
    <div className="min-h-screen bg-bg-primary flex">
      {/* Left side - Form */}
      <div className="flex-1 flex items-center justify-center p-8 relative">
        {/* Subtle background pattern */}
        <div className="absolute inset-0 bg-mesh opacity-50" />

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
          className="w-full max-w-md relative"
        >
          {/* Logo */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.1 }}
            className="flex items-center gap-4 mb-10"
          >
            <div className="relative">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-info to-purple-500 flex items-center justify-center shadow-glow">
                <Wallet className="w-7 h-7 text-white" />
              </div>
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
                className="absolute -top-1 -right-1"
              >
                <Sparkles className="w-4 h-4 text-warning" />
              </motion.div>
            </div>
            <div>
              <h1 className="text-3xl font-bold text-text-primary tracking-tight">Prestamos</h1>
              <p className="text-sm text-text-muted font-medium uppercase tracking-wider">Pro Edition</p>
            </div>
          </motion.div>

          {/* Form Card */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2, duration: 0.5 }}
            className="bg-white border border-border rounded-3xl p-8 shadow-premium"
          >
            <h2 className="text-2xl font-bold text-text-primary mb-1">Bienvenido</h2>
            <p className="text-text-secondary mb-8">Ingresa para acceder al sistema</p>

            {error && (
              <motion.div
                initial={{ opacity: 0, y: -10, scale: 0.95 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                className="mb-6 p-4 bg-danger/5 border border-danger/20 rounded-2xl text-danger text-sm flex items-center gap-3"
              >
                <div className="w-8 h-8 rounded-full bg-danger/10 flex items-center justify-center flex-shrink-0">
                  <Lock className="w-4 h-4" />
                </div>
                <span>{error}</span>
              </motion.div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              <Input
                label="Usuario"
                placeholder="Ingresa tu usuario"
                icon={Mail}
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                required
              />

              <Input
                label="Contrasena"
                type="password"
                placeholder="Ingresa tu contrasena"
                icon={Lock}
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                required
              />

              <Button
                type="submit"
                className="w-full h-14 text-base mt-2"
                isLoading={isLoading}
              >
                Iniciar Sesion
                <ArrowRight className="w-5 h-5" />
              </Button>
            </form>
          </motion.div>

          {/* Footer */}
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.5 }}
            className="text-center text-text-muted text-sm mt-8"
          >
            Sistema de Prestamos v2.0
          </motion.p>
        </motion.div>
      </div>

      {/* Right side - Visual */}
      <div className="hidden lg:flex flex-1 items-center justify-center relative overflow-hidden">
        {/* Gradient background */}
        <div className="absolute inset-0 bg-gradient-to-br from-info via-blue-600 to-purple-600" />

        {/* Animated mesh gradient */}
        <motion.div
          animate={{
            backgroundPosition: ['0% 0%', '100% 100%', '0% 0%'],
          }}
          transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
          className="absolute inset-0 opacity-30"
          style={{
            backgroundImage: 'radial-gradient(at 40% 20%, rgba(255,255,255,0.3) 0px, transparent 50%), radial-gradient(at 80% 0%, rgba(255,255,255,0.2) 0px, transparent 50%), radial-gradient(at 0% 50%, rgba(255,255,255,0.2) 0px, transparent 50%), radial-gradient(at 80% 100%, rgba(255,255,255,0.1) 0px, transparent 50%)',
            backgroundSize: '200% 200%',
          }}
        />

        {/* Floating orbs */}
        <motion.div
          animate={{ y: [-10, 10, -10], x: [-5, 5, -5] }}
          transition={{ duration: 8, repeat: Infinity, ease: 'easeInOut' }}
          className="absolute top-1/4 left-1/4 w-64 h-64 bg-white/10 rounded-full blur-3xl"
        />
        <motion.div
          animate={{ y: [10, -10, 10], x: [5, -5, 5] }}
          transition={{ duration: 10, repeat: Infinity, ease: 'easeInOut' }}
          className="absolute bottom-1/4 right-1/4 w-80 h-80 bg-white/10 rounded-full blur-3xl"
        />

        {/* Content */}
        <div className="relative z-10 text-center px-12">
          {/* 3D Card Stack */}
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3, duration: 0.6 }}
            className="relative mb-12"
          >
            <div className="relative inline-block">
              {[0, 1, 2].map((i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.4 + i * 0.1 }}
                  style={{
                    transform: `translateY(${i * -8}px) scale(${1 - i * 0.05})`,
                    zIndex: 3 - i,
                  }}
                  className={`${i > 0 ? 'absolute inset-0' : ''} w-64 h-40 bg-white/20 backdrop-blur-sm rounded-3xl border border-white/30 shadow-2xl`}
                >
                  {i === 0 && (
                    <div className="p-6 h-full flex flex-col justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-8 rounded-lg bg-gradient-to-r from-yellow-400 to-orange-400" />
                        <div className="flex-1">
                          <div className="w-20 h-2 bg-white/40 rounded" />
                          <div className="w-14 h-2 bg-white/30 rounded mt-1" />
                        </div>
                      </div>
                      <div>
                        <p className="text-white/60 text-xs mb-1">Balance Total</p>
                        <p className="text-white text-2xl font-bold">RD$ 1,234,567</p>
                      </div>
                    </div>
                  )}
                </motion.div>
              ))}
            </div>
          </motion.div>

          <motion.h2
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="text-4xl font-bold text-white mb-4"
          >
            Gestion Inteligente
          </motion.h2>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
            className="text-white/80 text-lg mb-8 max-w-md mx-auto"
          >
            Administra prestamos, clientes y cobranzas con un sistema moderno y eficiente
          </motion.p>

          {/* Feature pills */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.7 }}
            className="flex justify-center gap-3"
          >
            {features.map((feature, i) => (
              <motion.div
                key={feature.text}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.8 + i * 0.1 }}
                whileHover={{ scale: 1.05 }}
                className="flex items-center gap-2 px-4 py-2 bg-white/10 backdrop-blur-sm rounded-full border border-white/20"
              >
                <feature.icon className="w-4 h-4 text-white" />
                <span className="text-sm text-white font-medium">{feature.text}</span>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </div>
    </div>
  )
}
