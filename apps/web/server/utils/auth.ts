import type { H3Event } from 'h3'
import { createError, deleteCookie, getCookie, getRequestHeader, setCookie } from 'h3'

const COOKIE_NAME = 'betstamp_demo_session'

function configuredPassword() {
  const config = useRuntimeConfig()
  return config.DEMO_PASSWORD || process.env.DEMO_PASSWORD || 'betstamp-demo'
}

export function isAuthenticated(event: H3Event) {
  const expected = configuredPassword()
  const value = getCookie(event, COOKIE_NAME)
  return value === expected
}

export function isCookieHeaderAuthenticated(cookieHeader: string | null | undefined) {
  if (!cookieHeader) return false
  const expected = configuredPassword()
  return cookieHeader
    .split(';')
    .map((part) => part.trim())
    .some((part) => part === `${COOKIE_NAME}=${expected}`)
}

export function requireAuthenticated(event: H3Event) {
  if (!isAuthenticated(event)) {
    throw createError({ statusCode: 401, statusMessage: 'Authentication required' })
  }
}

export function setAuthenticated(event: H3Event) {
  const forwardedProto = getRequestHeader(event, 'x-forwarded-proto')
  setCookie(event, COOKIE_NAME, configuredPassword(), {
    httpOnly: true,
    sameSite: 'lax',
    secure: forwardedProto === 'https',
    path: '/',
    maxAge: 60 * 60 * 12,
  })
}

export function clearAuthenticated(event: H3Event) {
  deleteCookie(event, COOKIE_NAME, { path: '/' })
}
