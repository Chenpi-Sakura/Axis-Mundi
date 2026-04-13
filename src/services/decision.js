/**
 * 决策服务 - 与后端 API 交互
 */

// API 基础地址
const API_BASE = import.meta.env.VITE_DECISION_API_URL || 'http://localhost:8000'

/**
 * 启动决策流程
 * @param {string} scenario - 场景描述
 * @param {object} contextData - 上下文数据
 * @returns {Promise<{decision_id: string, status: string, message: string}>}
 */
export async function startDecision(scenario, contextData = {}) {
  const response = await fetch(`${API_BASE}/api/decision/start`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      scenario,
      context_data: contextData
    })
  })
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: '请求失败' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }
  
  return response.json()
}

/**
 * 获取决策结果
 * @param {string} decisionId
 * @returns {Promise<object>}
 */
export async function getDecisionResult(decisionId) {
  const response = await fetch(`${API_BASE}/api/decision/${decisionId}`)
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: '请求失败' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }
  
  return response.json()
}

/**
 * 订阅决策进度（SSE 流式）
 * @param {string} decisionId
 * @param {Function} onEvent - 事件回调
 * @returns {Function} 取消订阅函数
 */
export function subscribeDecisionStream(decisionId, onEvent) {
  const eventSource = new EventSource(`${API_BASE}/api/decision/${decisionId}/stream`)
  
  // 连接成功
  eventSource.addEventListener('connected', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'connected', data })
  })
  
  // 阶段切换
  eventSource.addEventListener('phase', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'phase', data })
  })
  
  // 智能体初始方案
  eventSource.addEventListener('agent_initial', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'agent_initial', data })
  })
  
  // 辩论开始
  eventSource.addEventListener('debate_start', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'debate_start', data })
  })
  
  // 智能体修订方案
  eventSource.addEventListener('agent_revised', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'agent_revised', data })
  })
  
  // 完成
  eventSource.addEventListener('completed', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'completed', data })
    eventSource.close()
  })
  
  // 错误
  eventSource.addEventListener('error', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'error', data })
    eventSource.close()
  })
  
  // 心跳
  eventSource.addEventListener('heartbeat', (event) => {
    const data = JSON.parse(event.data)
    onEvent({ type: 'heartbeat', data })
  })
  
  // 返回取消订阅函数
  return () => {
    eventSource.close()
  }
}

/**
 * 获取决策历史
 * @param {number} limit
 * @param {number} offset
 * @returns {Promise<Array>}
 */
export async function getDecisionHistory(limit = 20, offset = 0) {
  const response = await fetch(`${API_BASE}/api/decision/history?limit=${limit}&offset=${offset}`)
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  
  return response.json()
}

/**
 * 删除决策记录
 * @param {string} decisionId
 */
export async function deleteDecision(decisionId) {
  const response = await fetch(`${API_BASE}/api/decision/${decisionId}`, {
    method: 'DELETE'
  })
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  
  return response.json()
}

/**
 * 重新运行决策
 * @param {string} decisionId
 * @returns {Promise<{decision_id: string, status: string, message: string}>}
 */
export async function rerunDecision(decisionId) {
  const response = await fetch(`${API_BASE}/api/decision/${decisionId}/rerun`, {
    method: 'POST'
  })
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  
  return response.json()
}

/**
 * 健康检查
 */
export async function checkApiHealth() {
  try {
    const response = await fetch(`${API_BASE}/health`)
    return response.ok
  } catch {
    return false
  }
}
