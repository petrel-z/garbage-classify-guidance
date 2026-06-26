import request from './request'

export interface RecognizeItem {
  name: string
  category_code: string
  category_name: string
  category_color: string
  definition: string
  processing_method: string
  disposal_notes: string
  confidence: number
  source: string
}

export interface RecognizeResult {
  items: RecognizeItem[]
  query_text?: string
  image_url?: string
}

export const recognizeApi = {
  byImage: (file: File, cityId: number) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('city_id', String(cityId))
    return request.post('/recognize/image', formData)
  },
  byText: (queryText: string, cityId: number) => {
    const formData = new FormData()
    formData.append('query_text', queryText)
    formData.append('city_id', String(cityId))
    return request.post('/recognize/text', formData)
  },
}
