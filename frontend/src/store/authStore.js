import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import api from '@/lib/api'

const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      organization: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,
      _hasHydrated: false,

      setHasHydrated: (state) => {
        set({ _hasHydrated: state })
      },

      login: async (username, password) => {
        set({ isLoading: true, error: null })
        try {
          const formData = new FormData()
          formData.append('username', username)
          formData.append('password', password)

          const response = await api.post('/auth/login', formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
          })

          const { access_token, user } = response.data

          // Set token for future requests BEFORE updating state
          api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`

          set({
            user,
            token: access_token,
            isAuthenticated: true,
            isLoading: false
          })

          // Fetch organization info if user has one
          if (user.organization_id) {
            get().fetchOrganization()
          }

          return { success: true }
        } catch (error) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Error al iniciar sesión'
          })
          return { success: false, error: error.response?.data?.detail }
        }
      },

      fetchOrganization: async () => {
        try {
          const response = await api.get('/organizations/current')
          set({ organization: response.data })
        } catch (error) {
          console.error('Error fetching organization:', error)
        }
      },

      register: async (userData) => {
        set({ isLoading: true, error: null })
        try {
          await api.post('/auth/register', userData)
          set({ isLoading: false })
          return { success: true }
        } catch (error) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Error al registrar'
          })
          return { success: false, error: error.response?.data?.detail }
        }
      },

      logout: () => {
        set({
          user: null,
          token: null,
          organization: null,
          isAuthenticated: false
        })
        delete api.defaults.headers.common['Authorization']
        // Clear localStorage
        localStorage.removeItem('auth-storage')
      },

      initAuth: () => {
        const token = get().token
        if (token) {
          api.defaults.headers.common['Authorization'] = `Bearer ${token}`
          // Asegurarse de que isAuthenticated esté en true si hay token
          if (!get().isAuthenticated) {
            set({ isAuthenticated: true })
          }
        }
      }
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        token: state.token,
        organization: state.organization,
        isAuthenticated: state.isAuthenticated
      }),
      onRehydrateStorage: () => (state) => {
        // Este callback se llama cuando zustand termina de cargar desde localStorage
        if (state) {
          state.setHasHydrated(true)
          // Inicializar el header de Authorization si hay token
          if (state.token) {
            api.defaults.headers.common['Authorization'] = `Bearer ${state.token}`
          }
        }
      }
    }
  )
)

// Hook para esperar a que el store esté hidratado
export const useHasHydrated = () => useAuthStore((state) => state._hasHydrated)

export default useAuthStore
