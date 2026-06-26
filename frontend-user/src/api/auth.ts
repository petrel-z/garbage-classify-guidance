import request from './request'

export interface RegisterParams {
  username: string
  password: string
  confirm_password: string
}

export interface LoginParams {
  username: string
  password: string
}

export interface TokenData {
  access_token: string
  token_type: string
}

export interface UserInfo {
  id: number
  username: string
  phone: string | null
  email: string | null
  current_city_id: number | null
  current_city_name: string | null
  created_at: string | null
}

export const authApi = {
  register: (data: RegisterParams) => request.post('/auth/register', data),
  login: (data: LoginParams) => request.post('/auth/login', data),
  refresh: () => request.post('/auth/refresh'),
  getMe: () => request.get('/auth/me'),
}
