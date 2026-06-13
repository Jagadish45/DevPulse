import axios from 'axios'

const api = axios.create({
  baseURL: (import.meta.env.VITE_API_URL || 'http://localhost:8000') + '/api'
})

api.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export const fetchDashboard = () => api.get('/dashboard')
export const fetchPRDetail = (owner, repo, number) =>
  api.get(`/pr/${owner}/${repo}/${number}`)
export const fetchAgentLog = () => api.get('/agent-log')
export const fetchMe = () =>
  axios.get((import.meta.env.VITE_API_URL || 'http://localhost:8000') + '/auth/me', {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
  })
