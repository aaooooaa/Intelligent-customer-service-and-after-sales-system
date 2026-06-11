import request from './request'

export function sendMessage(data) {
  return request.post('/chat/message', data)
}

export function getChatHistory(sessionId) {
  return request.get(`/chat/history/${sessionId}`)
}

export function getMyChatSessions() {
  return request.get('/chat/sessions')
}

export function createChatSession() {
  return request.post('/chat/sessions')
}
