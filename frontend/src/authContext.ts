import { createContext } from 'react'

export interface AuthUser {
  username: string
  role: 'admin' | 'viewer'
  is_active: boolean
  created_at: string
}

export interface AuthContextValue {
  token: string | null
  user: AuthUser | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)