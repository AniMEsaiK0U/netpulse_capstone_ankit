const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')
const apiOrigin = apiBaseUrl
  ? new URL(apiBaseUrl).origin
  : window.location.origin

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
    this.name = 'ApiError'
  }
}

export interface ApiRequestOptions extends RequestInit {
  token?: string
}

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { token, ...requestOptions } = options
  const target = apiBaseUrl
    ? new URL(path.replace(/^\/+/, ''), `${apiBaseUrl}/`)
    : new URL(path, window.location.origin)

  if (target.origin !== apiOrigin) {
    throw new Error('API requests must use the configured backend origin.')
  }

  const headers = new Headers(requestOptions.headers)
  if (token && target.origin === apiOrigin) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  if (typeof requestOptions.body === 'string' && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(apiBaseUrl ? target.toString() : path, {
    ...requestOptions,
    headers,
  })

  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: unknown } | null
    const message = response.status === 401
      ? 'Your session has expired. Please sign in again.'
      : response.status === 403
        ? 'You do not have permission to perform this action.'
        : response.status === 422
          ? 'Please check the submitted information.'
          : typeof body?.detail === 'string'
            ? body.detail
            : `Request failed (${response.status}).`
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) return undefined as T
  return await response.json() as T
}