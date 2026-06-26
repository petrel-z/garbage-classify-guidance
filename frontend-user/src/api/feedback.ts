import request from './request'

export interface FeedbackParams {
  content: string
  contact?: string
}

export const feedbackApi = {
  create: (data: FeedbackParams) => request.post('/feedbacks', data),
}
