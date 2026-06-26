import request from './request'

export interface City {
  id: number
  name: string
  code: string
}

export const cityApi = {
  list: () => request.get('/cities'),
  switchCity: (cityId: number) => request.put(`/cities/me?city_id=${cityId}`),
}
