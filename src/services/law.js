/**
 * 法律法规数据库 API 服务
 */
const API_BASE = 'http://localhost:8000/api/laws'
const RAG_API_BASE = 'http://localhost:8000/api/rag'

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

/**
 * RAG 语义检索
 * @param {string} query 检索查询
 * @param {number} topK 返回条数，默认 5
 * @param {string} sourceType 限定来源（regulation / sop / case），留空查全部
 */
export async function searchRAG({ query, topK = 5, sourceType = '' } = {}) {
  const searchParams = new URLSearchParams()
  searchParams.append('query', query)
  searchParams.append('top_k', topK)
  if (sourceType) searchParams.append('source_type', sourceType)

  const response = await fetch(`${RAG_API_BASE}/search?${searchParams}`)
  if (!response.ok) throw new Error('RAG 检索失败')
  return response.json()
}

/**
 * 手动触发 RAG 全量重新索引
 */
export async function reindexRAG() {
  const response = await fetch(`${RAG_API_BASE}/reindex`, { method: 'POST' })
  if (!response.ok) throw new Error('重新索引失败')
  return response.json()
}

/**
 * 手动触发 PDF 摄入
 * @param {boolean} force 清空 regulations 表后重新摄入
 */
export async function ingestRAG(force = false) {
  const response = await fetch(`${RAG_API_BASE}/ingest?force=${force}`, { method: 'POST' })
  if (!response.ok) throw new Error('PDF 摄入失败')
  return response.json()
}

/**
 * 获取 RAG 知识库状态
 */
export async function getRAGStatus() {
  const response = await fetch(`${RAG_API_BASE}/status`)
  if (!response.ok) throw new Error('获取 RAG 状态失败')
  return response.json()
}
