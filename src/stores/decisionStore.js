/**
 * 决策状态管理
 */
import { reactive, computed } from 'vue'
import { 
  startDecision, 
  getDecisionResult, 
  subscribeDecisionStream,
  getDecisionHistory,
  deleteDecision,
  rerunDecision,
  checkApiHealth
} from '../services/decision'

// 智能体名称映射
export const AGENT_NAMES = {
  'Efficiency': '效率型',
  'Safety': '安全型',
  'Cost': '成本型',
  'Compliance': '合规型'
}

// 阶段名称映射
export const PHASE_NAMES = {
  'initial': '生成初始方案',
  'debate': '交叉质询修订',
  'evaluation': '评估排序'
}

// 状态
export const decisionState = reactive({
  // API 状态
  apiOnline: false,
  checkingApi: false,
  
  // 当前决策状态
  currentDecisionId: null,
  status: 'idle', // idle, running, completed, failed
  error: '',
  
  // 流程进度
  currentPhase: null, // initial, debate, evaluation
  progress: {
    agentsInitial: [], // 已完成初始方案的智能体
    debateProgress: [], // 正在辩论的智能体
    agentsRevised: []   // 已完成修订的智能体
  },
  
  // 方案数据
  initialPlans: {},     // { agent: plan }
  revisedPlans: {},     // { agent: plan }
  topPlans: [],        // 排名前3
  fullRanking: [],     // 完整排名
  
  // 历史记录
  history: [],
  historyLoading: false,
  
  // SSE 订阅
  unsubscribe: null
})

// 计算属性
export const isRunning = computed(() => decisionState.status === 'running')
export const isCompleted = computed(() => decisionState.status === 'completed')
export const isFailed = computed(() => decisionState.status === 'failed')

// 检查 API 状态
export async function checkApiStatus() {
  decisionState.checkingApi = true
  try {
    decisionState.apiOnline = await checkApiHealth()
  } catch {
    decisionState.apiOnline = false
  } finally {
    decisionState.checkingApi = false
  }
}

// 处理 SSE 事件
function handleSseEvent(event) {
  switch (event.type) {
    case 'connected':
      console.log('[Decision] SSE 已连接')
      break
      
    case 'phase':
      decisionState.currentPhase = event.data.phase
      decisionState.progress.agentsInitial = []
      decisionState.progress.agentsRevised = []
      break
      
    case 'agent_initial':
      decisionState.initialPlans[event.data.agent] = event.data.plan
      if (!decisionState.progress.agentsInitial.includes(event.data.agent)) {
        decisionState.progress.agentsInitial.push(event.data.agent)
      }
      break
      
    case 'debate_start':
      if (!decisionState.progress.debateProgress.includes(event.data.agent)) {
        decisionState.progress.debateProgress.push(event.data.agent)
      }
      break
      
    case 'agent_revised':
      decisionState.revisedPlans[event.data.agent] = event.data.plan
      decisionState.progress.agentsRevised.push(event.data.agent)
      // 从辩论中移除
      const idx = decisionState.progress.debateProgress.indexOf(event.data.agent)
      if (idx > -1) decisionState.progress.debateProgress.splice(idx, 1)
      break
      
    case 'completed':
      decisionState.status = 'completed'
      decisionState.topPlans = event.data.top_plans || []
      decisionState.fullRanking = event.data.full_ranking || []
      // 清理订阅
      if (decisionState.unsubscribe) {
        decisionState.unsubscribe()
        decisionState.unsubscribe = null
      }
      break
      
    case 'error':
      decisionState.status = 'failed'
      decisionState.error = event.data.message || '决策执行失败'
      break
      
    case 'heartbeat':
      // 心跳，可用于显示连接状态
      break
  }
}

// 启动决策
export async function startNewDecision(scenario, contextData = {}) {
  // 重置状态
  resetDecisionState()
  decisionState.status = 'running'
  
  try {
    // 启动决策
    const result = await startDecision(scenario, contextData)
    decisionState.currentDecisionId = result.decision_id
    
    // 订阅 SSE 流
    decisionState.unsubscribe = subscribeDecisionStream(
      result.decision_id,
      handleSseEvent
    )
    
    return result
  } catch (error) {
    decisionState.status = 'failed'
    decisionState.error = error.message
    throw error
  }
}

// 获取决策结果
export async function fetchDecisionResult(decisionId) {
  try {
    const result = await getDecisionResult(decisionId)
    
    decisionState.currentDecisionId = decisionId
    decisionState.status = result.status
    decisionState.initialPlans = result.initial_plans || {}
    decisionState.revisedPlans = result.revised_plans || {}
    decisionState.topPlans = result.top_plans || []
    decisionState.fullRanking = result.full_ranking || []
    
    if (result.status === 'failed') {
      decisionState.error = result.error_message || '决策失败'
    }
    
    return result
  } catch (error) {
    decisionState.error = error.message
    throw error
  }
}

// 获取历史记录
export async function fetchDecisionHistory(limit = 20, offset = 0) {
  decisionState.historyLoading = true
  try {
    const history = await getDecisionHistory(limit, offset)
    decisionState.history = history
    return history
  } catch (error) {
    console.error('[Decision] 获取历史失败:', error)
    throw error
  } finally {
    decisionState.historyLoading = false
  }
}

// 删除决策
export async function removeDecisionRecord(decisionId) {
  try {
    await deleteDecision(decisionId)
    decisionState.history = decisionState.history.filter(h => h.id !== decisionId)
  } catch (error) {
    console.error('[Decision] 删除失败:', error)
    throw error
  }
}

// 重新运行
export async function restartDecision(decisionId) {
  resetDecisionState()
  decisionState.status = 'running'
  
  try {
    const result = await rerunDecision(decisionId)
    decisionState.currentDecisionId = result.decision_id
    
    decisionState.unsubscribe = subscribeDecisionStream(
      result.decision_id,
      handleSseEvent
    )
    
    return result
  } catch (error) {
    decisionState.status = 'failed'
    decisionState.error = error.message
    throw error
  }
}

// 重置决策状态
export function resetDecisionState() {
  if (decisionState.unsubscribe) {
    decisionState.unsubscribe()
    decisionState.unsubscribe = null
  }
  
  decisionState.currentDecisionId = null
  decisionState.status = 'idle'
  decisionState.error = ''
  decisionState.currentPhase = null
  decisionState.progress = {
    agentsInitial: [],
    debateProgress: [],
    agentsRevised: []
  }
  decisionState.initialPlans = {}
  decisionState.revisedPlans = {}
  decisionState.topPlans = []
  decisionState.fullRanking = []
}
