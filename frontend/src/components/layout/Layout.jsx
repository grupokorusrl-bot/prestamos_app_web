import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import Header from './Header'
import CommandPalette from '../ui/CommandPalette'
import FloatingActions from '../ui/FloatingActions'

export default function Layout() {
  return (
    <div className="min-h-screen bg-bg-primary">
      <Sidebar />

      <div className="ml-[260px]">
        <Header />

        <main className="p-6">
          <Outlet />
        </main>
      </div>

      {/* Global Command Palette (Cmd+K) */}
      <CommandPalette />

      {/* Mobile Floating Action Button */}
      <FloatingActions />

      {/* Background grid pattern */}
      <div
        className="fixed inset-0 pointer-events-none opacity-[0.02]"
        style={{
          backgroundImage: 'linear-gradient(rgba(255,255,255,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.05) 1px, transparent 1px)',
          backgroundSize: '40px 40px'
        }}
      />
    </div>
  )
}
