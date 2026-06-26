import request from './request'

export interface HistoryItem {
  id: number
  query_type: 'photo' | 'text'
  query_text: string | null
  image_url: string | null
  result_json: {
    items: Array<{
      name: string
      category_code: string
      category_name: string
      category_color: string
      definition: string
      processing_method: string
      disposal_notes: string
      confidence: number
      source: string
    }>
    query_text?: string
    image_url?: string
  }
  created_at: string
}

export interface HistoryListData {
  items: HistoryItem[]
  total: number
  page: number
  page_size: number
}

export const historyApi = {
  list: (page = 1, pageSize = 20) =>
    request.get(`/histories?page=${page}&page_size=${pageSize}`),
  detail: (id: number) => request.get(`/histories/${id}`),
  delete: (id: number) => request.delete(`/histories/${id}`),
}
