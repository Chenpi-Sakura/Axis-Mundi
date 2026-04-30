/**
 * 法律法规数据库 API 服务
 */
const API_BASE = 'http://localhost:8000/api/laws'

export async function fetchRegulations(params = {}) {
  const searchParams = new URLSearchParams()
  if (params.keyword) searchParams.append('keyword', params.keyword)
  if (params.category) searchParams.append('category', params.category)
  if (params.fuzzy) searchParams.append('fuzzy', 'true')
  searchParams.append('limit', params.limit || 20)
  searchParams.append('offset', params.offset || 0)

  const response = await fetch(`${API_BASE}/regulations?${searchParams}`)
  if (!response.ok) throw new Error('获取法规列表失败')
  return response.json()
}

export async function fetchRegulationById(id) {
  const response = await fetch(`${API_BASE}/regulations/${id}`)
  if (!response.ok) throw new Error('获取法规详情失败')
  return response.json()
}

export async function fetchSops(params = {}) {
  const searchParams = new URLSearchParams()
  if (params.keyword) searchParams.append('keyword', params.keyword)
  if (params.category) searchParams.append('category', params.category)
  if (params.department) searchParams.append('department', params.department)
  if (params.fuzzy) searchParams.append('fuzzy', 'true')
  searchParams.append('limit', params.limit || 20)
  searchParams.append('offset', params.offset || 0)

  const response = await fetch(`${API_BASE}/sops?${searchParams}`)
  if (!response.ok) throw new Error('获取SOP列表失败')
  return response.json()
}

export async function fetchSopById(id) {
  const response = await fetch(`${API_BASE}/sops/${id}`)
  if (!response.ok) throw new Error('获取SOP详情失败')
  return response.json()
}

export async function fetchCategories() {
  const response = await fetch(`${API_BASE}/categories`)
  if (!response.ok) throw new Error('获取分类失败')
  return response.json()
}
