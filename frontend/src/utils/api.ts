import Taro from '@tarojs/taro'

const API_BASE = typeof API_BASE_URL !== 'undefined' ? API_BASE_URL : 'http://127.0.0.1:8000'
const TOKEN_KEY = 'launch_planner_token'
const USER_KEY = 'launch_planner_user'

function getToken() {
  return Taro.getStorageSync(TOKEN_KEY)
}

export function getStoredUser() {
  return Taro.getStorageSync(USER_KEY)
}

export function clearSession() {
  Taro.removeStorageSync(TOKEN_KEY)
  Taro.removeStorageSync(USER_KEY)
}

async function request(options) {
  const token = getToken()
  const response = await Taro.request({
    timeout: 15000,
    ...options,
    url: `${API_BASE}${options.url}`,
    header: {
      'content-type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.header || {}),
    },
  })

  if (response.statusCode >= 400) {
    const message = response.data && response.data.detail ? response.data.detail : '\u8bf7\u6c42\u5931\u8d25'
    throw new Error(message)
  }
  return response.data
}

export async function loginWithWechat(nickname) {
  const loginResult = await Taro.login()
  const data = await request({
    url: '/auth/wechat/login',
    method: 'POST',
    data: {
      code: loginResult.code || `dev-${Date.now()}`,
      nickname,
    },
  })
  Taro.setStorageSync(TOKEN_KEY, data.access_token)
  Taro.setStorageSync(USER_KEY, data.user)
  return data
}

export function createCampaign(payload) {
  return request({
    url: '/campaigns',
    method: 'POST',
    data: payload,
  })
}

export async function uploadCampaignAsset(campaignId, filePath, fileName) {
  const token = getToken()
  const uploadRes = await Taro.uploadFile({
    url: `${API_BASE}/campaigns/${campaignId}/assets`,
    filePath,
    name: 'files',
    header: token ? { Authorization: `Bearer ${token}` } : {},
    formData: fileName ? { file_name: fileName } : {},
  })
  if (uploadRes.statusCode >= 400) {
    throw new Error('\u4e0a\u4f20\u7d20\u6750\u5931\u8d25')
  }
  const parsed = JSON.parse(uploadRes.data)
  return Array.isArray(parsed) ? parsed[0] : parsed
}

export function generateCampaign(campaignId) {
  return request({
    url: `/campaigns/${campaignId}/generate`,
    method: 'POST',
  })
}

export function getTask(taskId) {
  return request({
    url: `/tasks/${taskId}`,
    method: 'GET',
  })
}

export function getReport(reportId) {
  return request({
    url: `/reports/${reportId}`,
    method: 'GET',
  })
}

export function chatOnReport(reportId, prompt) {
  return request({
    url: `/reports/${reportId}/chat`,
    method: 'POST',
    data: { prompt },
  })
}

export async function getReportHistory() {
  const data = await request({
    url: '/reports/history',
    method: 'GET',
  })
  return data.items || []
}