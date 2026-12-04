import { useState } from 'react'
import type { ReactNode } from 'react'
import { apiRequest } from './apiClient'
import { AuthContext } from './authContext'
import type { AuthUser } from './authContext'

interface TokenResponse {
  access_token: string
  token_type: 'bearer'
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<{ token: string; user: AuthUser } | null>(null)

  async function login(username: string, password: string) {
    const tokenResponse = await apiRequest<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    })
    const user = await apiRequest<AuthUser>('/auth/me', {
      token: tokenResponse.access_token,
    })
    setSession({ token: tokenResponse.access_token, user })
  }

  function logout() {
    setSession(null)
  }

  return (
    <AuthContext.Provider
      value={{
        token: session?.token ?? null,
        user: session?.user ?? null,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}