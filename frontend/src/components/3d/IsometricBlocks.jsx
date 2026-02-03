import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'

export function IsometricBlock({
  className,
  size = 'md',
  color = '#1a1a1a',
  delay = 0,
  children
}) {
  const sizes = {
    sm: 'w-16 h-16',
    md: 'w-24 h-24',
    lg: 'w-32 h-32',
    xl: 'w-40 h-40'
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.5 }}
      whileHover={{
        rotateX: 62,
        rotateZ: -43,
        y: -5,
        transition: { duration: 0.2 }
      }}
      className={cn(
        'relative transform-gpu',
        sizes[size],
        className
      )}
      style={{
        transformStyle: 'preserve-3d',
        transform: 'rotateX(60deg) rotateZ(-45deg)',
      }}
    >
      {/* Top face */}
      <div
        className="absolute inset-0 rounded-lg"
        style={{
          background: color,
          borderTop: '1px solid rgba(255,255,255,0.1)',
          borderLeft: '1px solid rgba(255,255,255,0.1)',
        }}
      >
        {/* Dot pattern */}
        <div
          className="absolute inset-0 rounded-lg opacity-30"
          style={{
            backgroundImage: 'radial-gradient(circle, #444 1px, transparent 1px)',
            backgroundSize: '8px 8px'
          }}
        />
        {children}
      </div>

      {/* Right face */}
      <div
        className="absolute top-0 right-0 h-full w-4 origin-right rounded-r-lg"
        style={{
          background: 'linear-gradient(to right, rgba(0,0,0,0.3), rgba(0,0,0,0.5))',
          transform: 'rotateY(90deg) translateZ(0)',
          borderRight: '1px solid rgba(255,255,255,0.05)',
        }}
      />

      {/* Bottom face */}
      <div
        className="absolute bottom-0 left-0 w-full h-4 origin-bottom rounded-b-lg"
        style={{
          background: 'linear-gradient(to bottom, rgba(0,0,0,0.2), rgba(0,0,0,0.4))',
          transform: 'rotateX(-90deg) translateZ(0)',
          borderBottom: '1px solid rgba(255,255,255,0.05)',
        }}
      />
    </motion.div>
  )
}

export function IsometricStack({ className }) {
  const blocks = [
    { size: 'xl', color: '#1a1a1a', x: 0, y: 0, delay: 0 },
    { size: 'lg', color: '#222222', x: 20, y: -30, delay: 0.1 },
    { size: 'md', color: '#2a2a2a', x: 40, y: -55, delay: 0.2 },
    { size: 'sm', color: '#333333', x: 55, y: -75, delay: 0.3 },
  ]

  return (
    <div className={cn('relative w-64 h-64', className)}>
      {blocks.map((block, i) => (
        <div
          key={i}
          className="absolute"
          style={{
            left: block.x,
            top: 100 + block.y,
          }}
        >
          <IsometricBlock
            size={block.size}
            color={block.color}
            delay={block.delay}
          />
        </div>
      ))}

      {/* Floating particles */}
      {[...Array(6)].map((_, i) => (
        <motion.div
          key={`particle-${i}`}
          className="absolute w-1 h-1 bg-white/20 rounded-full"
          style={{
            left: 30 + Math.random() * 150,
            top: 30 + Math.random() * 150,
          }}
          animate={{
            y: [0, -10, 0],
            opacity: [0.2, 0.5, 0.2],
          }}
          transition={{
            duration: 2 + Math.random() * 2,
            repeat: Infinity,
            delay: Math.random() * 2,
          }}
        />
      ))}
    </div>
  )
}

export function IsometricGrid({ className }) {
  return (
    <div className={cn('relative', className)}>
      <div className="grid grid-cols-3 gap-4 transform rotate-45">
        {[...Array(9)].map((_, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: i * 0.05 }}
            whileHover={{ scale: 1.05, zIndex: 10 }}
            className="w-20 h-20 rounded-lg bg-bg-secondary border border-border relative overflow-hidden"
          >
            <div
              className="absolute inset-0 opacity-20"
              style={{
                backgroundImage: 'radial-gradient(circle, #444 1px, transparent 1px)',
                backgroundSize: '6px 6px'
              }}
            />
          </motion.div>
        ))}
      </div>
    </div>
  )
}

export function FloatingCube({ className, size = 60, delay = 0 }) {
  return (
    <motion.div
      className={cn('relative', className)}
      style={{
        width: size,
        height: size,
        transformStyle: 'preserve-3d',
      }}
      animate={{
        rotateX: [0, 360],
        rotateY: [0, 360],
      }}
      transition={{
        duration: 20,
        repeat: Infinity,
        ease: 'linear',
        delay,
      }}
    >
      {/* Cube faces */}
      {['front', 'back', 'left', 'right', 'top', 'bottom'].map((face, i) => {
        const transforms = {
          front: `translateZ(${size/2}px)`,
          back: `translateZ(-${size/2}px) rotateY(180deg)`,
          left: `translateX(-${size/2}px) rotateY(-90deg)`,
          right: `translateX(${size/2}px) rotateY(90deg)`,
          top: `translateY(-${size/2}px) rotateX(90deg)`,
          bottom: `translateY(${size/2}px) rotateX(-90deg)`,
        }

        return (
          <div
            key={face}
            className="absolute inset-0 border border-border-hover rounded"
            style={{
              transform: transforms[face],
              background: 'rgba(26, 26, 26, 0.8)',
              backdropFilter: 'blur(4px)',
            }}
          >
            <div
              className="absolute inset-0 opacity-30"
              style={{
                backgroundImage: 'radial-gradient(circle, #444 1px, transparent 1px)',
                backgroundSize: '8px 8px'
              }}
            />
          </div>
        )
      })}
    </motion.div>
  )
}
