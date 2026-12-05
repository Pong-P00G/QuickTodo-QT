import axios from 'axios'

import { API_BASE_URL } from '../lib/http'
import type {
  Reminder,
  ReminderCreateInput,
  ReminderUpdateInput,
} from '../lib/types'

let baseUrlOverride: string | null = null

export function setRemindersBaseUrl(url: string | null): void {
  baseUrlOverride = url
}

async function request<T>(
  token: string | null,
  method: string,
  path: string,
  body?: object,
): Promise<T> {
  const headers: Record<string, string> = {}
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await axios.request<T>({
    baseURL: `${baseUrlOverride ?? API_BASE_URL}/reminders`,
    url: path,
    method,
    data: body,
    timeout: 15000,
    headers: Object.keys(headers).length ? headers : undefined,
  })
  return response.data
}

export const remindersApi = {
  list: (token?: string | null) => request<Reminder[]>(token ?? null, 'GET', '/'),
  due: (token?: string | null) => request<Reminder[]>(token ?? null, 'GET', '/due'),
  get: (token: string | null, reminderId: number) =>
    request<Reminder>(token, 'GET', `/${reminderId}`),
  create: (token: string | null, payload: ReminderCreateInput) =>
    request<Reminder>(token, 'POST', '/', payload),
  update: (token: string | null, reminderId: number, payload: ReminderUpdateInput) =>
    request<Reminder>(token, 'PATCH', `/${reminderId}`, payload),
  remove: (token: string | null, reminderId: number) =>
    request<void>(token, 'DELETE', `/${reminderId}`),
}

export type RemindersApi = typeof remindersApi
