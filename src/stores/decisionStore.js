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
  currentPhase: null, // initial, debate, voting, evaluation
  progress: {
    agentsInitial: [], // 已完成初始方案的智能体
    debateProgress: [], // 正在辩论的智能体
    agentsRevised: [],   // 已完成修订的智能体
    votesReceived: []   // 已完成投票的智能体
  },

  // 方案数据
  initialPlans: {},     // { agent: plan }
  revisedPlans: {},     // { agent: plan }
  topPlans: [],        // 排名前3
  fullRanking: [],     // 完整排名

  // 投票数据
  votes: {},           // { voter: choice }
  voteTally: {},       // { agent: count }
  voteResponses: {},   // { voter: full LLM response }
  
  // 聊天气泡消息
  messages: [],        // [{id, type, agent, content, timestamp}]
  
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

// 消息 ID 计数器
let messageId = 0

// 处理 SSE 事件
function handleSseEvent(event) {
  switch (event.type) {
    case 'connected':
      console.log('[Decision] SSE 已连接')
      // 添加连接消息
      decisionState.messages.push({
        id: ++messageId,
        type: 'system',
        agent: '系统',
        content: '已连接到决策引擎，智能体开始协作分析...',
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
      break
      
    case 'phase':
      decisionState.currentPhase = event.data.phase
      decisionState.progress.agentsInitial = []
      decisionState.progress.agentsRevised = []
      decisionState.progress.votesReceived = []
      // 添加阶段消息
      const phaseNames = {
        'initial': '开始生成初始方案',
        'debate': '进入交叉质询阶段',
        'voting': '进入匿名投票环节',
        'evaluation': '评估方案并排序'
      }
      decisionState.messages.push({
        id: ++messageId,
        type: 'system',
        agent: '系统',
        content: phaseNames[event.data.phase] || event.data.message,
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
      break
      
    case 'agent_initial':
      decisionState.initialPlans[event.data.agent] = event.data.plan
      if (!decisionState.progress.agentsInitial.includes(event.data.agent)) {
        decisionState.progress.agentsInitial.push(event.data.agent)
      }
      // 添加智能体消息
      decisionState.messages.push({
        id: ++messageId,
        type: 'initial',
        agent: event.data.agent,
        content: event.data.plan,
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
      break
      
    case 'debate_start':
      if (!decisionState.progress.debateProgress.includes(event.data.agent)) {
        decisionState.progress.debateProgress.push(event.data.agent)
      }
      // 添加辩论开始消息
      decisionState.messages.push({
        id: ++messageId,
        type: 'debate_start',
        agent: event.data.agent,
        content: `【${event.data.agent}】专家开始审阅其他方案并提出修订意见...`,
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
      break
      
    case 'agent_revised':
      decisionState.revisedPlans[event.data.agent] = event.data.plan
      decisionState.progress.agentsRevised.push(event.data.agent)
      // 从辩论中移除
      const idx = decisionState.progress.debateProgress.indexOf(event.data.agent)
      if (idx > -1) decisionState.progress.debateProgress.splice(idx, 1)
      // 添加修订消息
      decisionState.messages.push({
        id: ++messageId,
        type: 'revised',
        agent: event.data.agent,
        content: event.data.plan,
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
      break
      
    case 'vote':
      decisionState.votes[event.data.voter] = event.data.choice
      decisionState.voteResponses[event.data.voter] = event.data.response
      if (!decisionState.progress.votesReceived.includes(event.data.voter)) {
        decisionState.progress.votesReceived.push(event.data.voter)
      }
      decisionState.messages.push({
        id: ++messageId,
        type: 'vote',
        agent: event.data.voter,
        content: `【${event.data.voter}】投票给了【${event.data.choice}】专家的方案`,
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
      break

    case 'completed':
      decisionState.status = 'completed'
      decisionState.topPlans = event.data.top_plans || []
      decisionState.fullRanking = event.data.full_ranking || []
      decisionState.voteTally = event.data.vote_tally || {}
      // 补全可能未收到的投票事件
      if (event.data.votes) {
        for (const [voter, choice] of Object.entries(event.data.votes)) {
          if (!decisionState.votes[voter]) {
            decisionState.votes[voter] = choice
          }
        }
      }
      // 添加完成消息
      const tallyText = Object.entries(decisionState.voteTally)
        .map(([k, v]) => `${k}: ${v}票`)
        .join('，')
      decisionState.messages.push({
        id: ++messageId,
        type: 'system',
        agent: '系统',
        content: `决策完成！票数统计：${tallyText}`,
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
      // 清理订阅
      if (decisionState.unsubscribe) {
        decisionState.unsubscribe()
        decisionState.unsubscribe = null
      }
      break
      
    case 'error':
      decisionState.status = 'failed'
      decisionState.error = event.data.message || '决策执行失败'
      decisionState.messages.push({
        id: ++messageId,
        type: 'error',
        agent: '系统',
        content: `错误: ${event.data.message}`,
        timestamp: new Date().toLocaleTimeString('zh-CN')
      })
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
    decisionState.voteTally = result.vote_tally || {}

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
    agentsRevised: [],
    votesReceived: []
  }
  decisionState.initialPlans = {}
  decisionState.revisedPlans = {}
  decisionState.topPlans = []
  decisionState.fullRanking = []
  decisionState.votes = {}
  decisionState.voteTally = {}
  decisionState.voteResponses = {}
  decisionState.messages = []
  messageId = 0
}
