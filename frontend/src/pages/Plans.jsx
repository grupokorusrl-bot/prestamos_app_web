import { motion } from 'framer-motion'
import { Check, X, Infinity, Users, FileText, UserCheck, ShoppingCart,
  Database, MessageCircle, Bot, Printer, WifiOff, Calendar, Settings, MapPin } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import PageTransition from '@/components/ui/PageTransition'

const plans = [
  { name: 'Eco', highlighted: false },
  { name: 'Emprendedor', highlighted: false },
  { name: 'Bronze', highlighted: true },
  { name: 'Plata', highlighted: false },
  { name: 'Oro', highlighted: false },
]

const features = [
  {
    name: 'Usuarios',
    icon: Users,
    values: ['1', '2', '3', '8', '15'],
    type: 'number'
  },
  {
    name: 'Préstamos',
    icon: FileText,
    values: ['100', '500', '3,000', '6,000', '∞'],
    type: 'number'
  },
  {
    name: 'Clientes',
    icon: UserCheck,
    values: ['100', '500', '3,000', '6,000', '∞'],
    type: 'number'
  },
  {
    name: 'Ventas',
    icon: ShoppingCart,
    values: ['∞', '∞', '∞', '∞', '∞'],
    type: 'number'
  },
  {
    name: 'Backup Diario',
    icon: Database,
    values: [true, true, true, true, true],
    type: 'boolean'
  },
  {
    name: 'Soporte vía WhatsApp & Email',
    icon: MessageCircle,
    values: [true, true, true, true, true],
    type: 'boolean'
  },
  {
    name: 'MensajeroBot',
    icon: Bot,
    values: [false, true, true, true, true],
    type: 'boolean'
  },
  {
    name: 'Imprimir contratos vía App',
    icon: Printer,
    values: [false, true, true, true, true],
    type: 'boolean'
  },
  {
    name: 'Función sin internet',
    icon: WifiOff,
    values: [false, true, true, true, true],
    type: 'boolean'
  },
  {
    name: 'Módulo de turnos',
    icon: Calendar,
    values: [false, false, true, true, true],
    type: 'boolean'
  },
  {
    name: 'Modificaciones al sistema',
    icon: Settings,
    values: [false, false, false, false, true],
    type: 'boolean'
  },
  {
    name: 'GPS en vivo',
    icon: MapPin,
    values: [false, false, false, false, true],
    type: 'boolean'
  },
]

function ValueCell({ value, type, highlighted }) {
  if (type === 'boolean') {
    return value ? (
      <Check className={`w-5 h-5 ${highlighted ? 'text-green-400' : 'text-green-500'}`} />
    ) : (
      <X className={`w-5 h-5 ${highlighted ? 'text-red-400' : 'text-red-500'}`} />
    )
  }

  if (value === '∞') {
    return <span className={`text-lg font-bold ${highlighted ? 'text-blue-300' : 'text-blue-600'}`}>∞</span>
  }

  return <span className={`font-semibold ${highlighted ? 'text-white' : 'text-text-primary'}`}>{value}</span>
}

export default function Plans() {
  return (
    <PageTransition>
      <div className="max-w-6xl mx-auto space-y-6">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-8"
        >
          <h1 className="text-3xl font-bold text-text-primary">
            <span className="text-primary">Planes</span>
          </h1>
          <p className="text-text-secondary mt-2">Selecciona el plan que mejor se adapte a tu negocio</p>
        </motion.div>

        {/* Plans Table */}
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              {/* Header Row - Plan Names */}
              <thead>
                <tr>
                  <th className="text-left p-4 bg-surface-secondary border-b border-border min-w-[200px]">
                    <span className="text-text-secondary font-medium">Características</span>
                  </th>
                  {plans.map((plan, index) => (
                    <th
                      key={plan.name}
                      className={`p-4 text-center min-w-[120px] border-b ${
                        plan.highlighted
                          ? 'bg-primary text-white'
                          : 'bg-surface-secondary border-border'
                      }`}
                    >
                      <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: index * 0.1 }}
                      >
                        <span className={`text-lg font-bold ${
                          plan.highlighted ? 'text-white' : 'text-text-primary'
                        }`}>
                          {plan.name}
                        </span>
                      </motion.div>
                    </th>
                  ))}
                </tr>
              </thead>

              {/* Feature Rows */}
              <tbody>
                {features.map((feature, featureIndex) => (
                  <motion.tr
                    key={feature.name}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: featureIndex * 0.05 }}
                    className={featureIndex % 2 === 0 ? 'bg-surface' : 'bg-surface-secondary/50'}
                  >
                    <td className="p-4 border-b border-border">
                      <div className="flex items-center gap-3">
                        <feature.icon className="w-5 h-5 text-text-muted" />
                        <span className="text-text-primary font-medium">{feature.name}</span>
                      </div>
                    </td>
                    {feature.values.map((value, planIndex) => {
                      const highlighted = plans[planIndex].highlighted
                      return (
                        <td
                          key={planIndex}
                          className={`p-4 text-center border-b ${
                            highlighted
                              ? 'bg-primary/90'
                              : 'border-border'
                          }`}
                        >
                          <div className="flex justify-center">
                            <ValueCell
                              value={value}
                              type={feature.type}
                              highlighted={highlighted}
                            />
                          </div>
                        </td>
                      )
                    })}
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Legend */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5 }}
          className="flex justify-center gap-8 text-sm text-text-secondary"
        >
          <div className="flex items-center gap-2">
            <Check className="w-4 h-4 text-green-500" />
            <span>Incluido</span>
          </div>
          <div className="flex items-center gap-2">
            <X className="w-4 h-4 text-red-500" />
            <span>No incluido</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-blue-600 font-bold">∞</span>
            <span>Ilimitado</span>
          </div>
        </motion.div>
      </div>
    </PageTransition>
  )
}
