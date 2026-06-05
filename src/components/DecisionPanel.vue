<template>
  <div class="decision-panel">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>多智能体决策引擎</h2>
      <p class="subtitle">融合四种专家视角，协同推演最优方案</p>
    </div>

    <div class="panel-grid" :class="{ 'input-collapsed': isRunning }">
      <!-- 左侧：输入区域 -->
      <div v-if="!isRunning" class="input-section">
        <!-- 场景输入 -->
        <div class="card scenario-card">
          <h3>
            <span class="icon">📋</span>
            决策场景
          </h3>
          <textarea
            v-model="scenario"
            placeholder="描述你的决策场景，例如：&#10;急救任务：从A点快速到达B点医院，沿途有城市快速路和低空无人机航线..."
            :disabled="isRunning"
          ></textarea>
          
          <!-- 快捷模板 -->
          <div class="templates">
            <button
              v-for="tpl in templates"
              :key="tpl.name"
              class="template-btn"
              @click="applyTemplate(tpl)"
              :disabled="isRunning"
            >
              {{ tpl.icon }} {{ tpl.name }}
            </button>
          </div>
        </div>

        <!-- 上下文数据 -->
        <div class="card context-card">
          <h3>
            <span class="icon">📊</span>
            上下文数据
            <button class="refresh-btn" @click="refreshContext" :disabled="isRunning">
              🔄 刷新
            </button>
          </h3>
          
          <div class="context-tabs">
            <button
              :class="['tab', { active: activeContextTab === 'uav' }]"
              @click="activeContextTab = 'uav'"
            >
              无人机 ({{ uavState.items.length }})
            </button>
            <button
              :class="['tab', { active: activeContextTab === 'zone' }]"
              @click="activeContextTab = 'zone'"
            >
              禁飞区 ({{ noFlyZoneState.zones.length }})
            </button>
            <button
              :class="['tab', { active: activeContextTab === 'weather' }]"
              @click="activeContextTab = 'weather'"
            >
              天气
            </button>
          </div>
          
          <div class="context-content">
            <!-- 无人机数据 -->
            <div v-if="activeContextTab === 'uav'" class="context-list">
              <div
                v-for="uav in uavState.items.slice(0, 5)"
                :key="uav.uav_id"
                class="context-item"
              >
                <span class="item-id">{{ uav.uav_id }}</span>
                <span class="item-status">{{ getMissionText(uav.current_mission_state) }}</span>
                <span class="item-battery" :class="{ low: uav.battery_percent <= 30 }">
                  🔋 {{ uav.battery_percent }}%
                </span>
              </div>
              <div v-if="uavState.items.length > 5" class="context-more">
                还有 {{ uavState.items.length - 5 }} 架无人机...
              </div>
            </div>
            
            <!-- 禁飞区数据 -->
            <div v-if="activeContextTab === 'zone'" class="context-list">
              <div
                v-for="zone in noFlyZoneState.zones"
                :key="zone.id"
                class="context-item"
              >
                <span class="item-id">{{ zone.name }}</span>
                <span class="item-level" :class="zone.level">{{ getLevelText(zone.level) }}</span>
              </div>
            </div>
            
            <!-- 天气数据 -->
            <div v-if="activeContextTab === 'weather'" class="context-weather">
              <div class="weather-item">
                <span class="weather-label">天气状况</span>
                <span class="weather-value">{{ airspaceState.weather?.condition || '未知' }}</span>
              </div>
              <div class="weather-item">
                <span class="weather-label">气温</span>
                <span class="weather-value">{{ airspaceState.weather?.temperature || '--' }}°C</span>
              </div>
              <div class="weather-item">
                <span class="weather-label">风力</span>
                <span class="weather-value">{{ airspaceState.weather?.windLevel || '--' }} 级</span>
              </div>
              <div class="weather-item">
                <span class="weather-label">能见度</span>
                <span class="weather-value">{{ airspaceState.weather?.visibility || '--' }} km</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 启动按钮 -->
        <button
          class="start-btn"
          :class="{ running: isRunning }"
          @click="handleStartDecision"
          :disabled="!canStart"
        >
          <span v-if="!isRunning">🚀 启动决策</span>
          <span v-else>⚙️ 决策进行中...</span>
        </button>
        
        <!-- API 状态提示 -->
        <div class="api-status" :class="{ offline: !decisionState.apiOnline }">
          {{ decisionState.apiOnline ? '✓ 后端服务在线' : '✗ 后端服务离线，请启动 backend/main.py' }}
        </div>
      </div>

      <!-- 中间：流程展示 -->
      <div class="process-section">
        <div class="card process-card">
          <h3>
            <span class="icon">🔄</span>
            决策流程
          </h3>
          
          <div class="process-flow">
            <!-- 阶段 1: 初始方案 -->
            <div class="phase" :class="{ active: currentPhase === 'initial' || isRunning }">
              <div class="phase-header">
                <span class="phase-num">1</span>
                <span class="phase-title">并行生成初始方案</span>
              </div>
              <div class="agents-row">
                <div
                  v-for="agent in ['Efficiency', 'Safety', 'Cost', 'Compliance']"
                  :key="agent"
                  class="agent-badge"
                  :class="{
                    done: progress.agentsInitial.includes(agent),
                    active: isRunning && currentPhase === 'initial' && !progress.agentsInitial.includes(agent)
                  }"
                >
                  <span class="agent-icon">{{ getAgentIcon(agent) }}</span>
                  <span class="agent-name">{{ getAgentName(agent) }}</span>
                </div>
              </div>
            </div>

            <!-- 连接线 -->
            <div class="connector" :class="{ active: (currentPhase === 'debate' && !isCompleted) || isCompleted }">
              <span class="arrow">↓</span>
            </div>

            <!-- 阶段 2: 辩论修订 -->
            <div class="phase" :class="{ active: currentPhase === 'debate' && !isCompleted }">
              <div class="phase-header">
                <span class="phase-num">2</span>
                <span class="phase-title">交叉质询与修订</span>
              </div>
              <div class="agents-row">
                <div
                  v-for="agent in ['Efficiency', 'Safety', 'Cost', 'Compliance']"
                  :key="agent"
                  class="agent-badge"
                  :class="{
                    done: progress.agentsRevised.includes(agent),
                    active: progress.debateProgress.includes(agent)
                  }"
                >
                  <span class="agent-icon">{{ getAgentIcon(agent) }}</span>
                  <span class="agent-name">{{ getAgentName(agent) }}</span>
                </div>
              </div>
            </div>

            <!-- 连接线 -->
            <div class="connector" :class="{ active: ['voting', 'evaluation'].includes(currentPhase) || isCompleted }">
              <span class="arrow">↓</span>
            </div>

            <!-- 阶段 3: 投票 -->
            <div class="phase" :class="{ active: currentPhase === 'voting' || (isCompleted && Object.keys(decisionState.votes).length > 0) }">
              <div class="phase-header">
                <span class="phase-num">3</span>
                <span class="phase-title">匿名投票（不可投自己）</span>
              </div>
              <div class="agents-row">
                <div
                  v-for="agent in ['Efficiency', 'Safety', 'Cost', 'Compliance']"
                  :key="agent"
                  class="agent-badge"
                  :class="{
                    done: progress.votesReceived.includes(agent) || (isCompleted && decisionState.votes[agent]),
                    active: currentPhase === 'voting' && !progress.votesReceived.includes(agent)
                  }"
                >
                  <span class="agent-icon">{{ getAgentIcon(agent) }}</span>
                  <span class="agent-name">{{ getAgentName(agent) }}</span>
                </div>
              </div>
            </div>

            <!-- 连接线 -->
            <div class="connector" :class="{ active: currentPhase === 'evaluation' || isCompleted }">
              <span class="arrow">↓</span>
            </div>

            <!-- 阶段 4: 票数排序 -->
            <div class="phase" :class="{ active: currentPhase === 'evaluation' || isCompleted }">
              <div class="phase-header">
                <span class="phase-num">4</span>
                <span class="phase-title">票数排序（平票按加权分决胜）</span>
              </div>
              <div class="weights-info">
                <span>效率 30%</span>
                <span>安全 35%</span>
                <span>成本 20%</span>
                <span>合规 15%</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 历史记录 -->
        <div class="card history-card">
          <h3>
            <span class="icon">📜</span>
            历史决策
          </h3>
          
          <div v-if="decisionState.historyLoading" class="loading">
            加载中...
          </div>
          <div v-else-if="decisionState.history.length === 0" class="empty">
            暂无历史记录
          </div>
          <div v-else class="history-list">
            <div
              v-for="item in decisionState.history.slice(0, 5)"
              :key="item.id"
              class="history-item"
              @click="loadHistoryItem(item)"
            >
              <div class="history-scenario">{{ item.scenario }}</div>
              <div class="history-meta">
                <span class="history-status" :class="item.status">{{ item.status }}</span>
                <span class="history-time">{{ formatTime(item.created_at) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：结果展示 -->
      <div class="result-section">
        <!-- 辩论过程中的聊天气泡 -->
        <div class="card chat-card" v-if="isRunning">
          <h3>
            <span class="icon">💬</span>
            辩论过程
            <span class="live-badge">● 辩论中</span>
          </h3>
          <div class="chat-container" ref="chatContainer">
            <div
              v-for="msg in decisionState.messages"
              :key="msg.id"
              class="chat-message"
              :class="[msg.type, getAgentClass(msg.agent)]"
            >
              <!-- 系统消息 -->
              <div v-if="msg.type === 'system'" class="system-msg">
                {{ msg.content }}
              </div>
              
              <!-- 辩论开始消息 -->
              <div v-else-if="msg.type === 'debate_start'" class="debate-start-msg">
                <span class="agent-tag">{{ msg.agent }}</span>
                {{ msg.content }}
              </div>
              
              <!-- 智能体消息 -->
              <div v-else class="agent-msg">
                <div class="msg-header">
                  <span class="msg-avatar">{{ getAgentIcon(msg.agent) }}</span>
                  <span class="msg-name">{{ getAgentName(msg.agent) }}专家</span>
                  <span class="msg-time">{{ msg.timestamp }}</span>
                </div>
                <div class="msg-bubble">
                  <div class="msg-content markdown-content" v-html="renderMarkdown(msg.content)"></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 空闲态：简洁引导（不撑高） -->
        <div v-if="!isRunning && !isCompleted && !isFailed" class="card idle-hint">
          <div class="idle-icon">💡</div>
          <p>配置场景后点击"启动决策"，4 位专家的辩论过程会显示在这里</p>
        </div>

        <!-- 优选方案卡片（仅在完成时显示） -->
        <div v-if="isCompleted" class="card result-card">
          <h3>
            <span class="icon">🏆</span>
            优选方案
          </h3>

          <!-- 完成结果列表 -->
          <div class="result-list">
            <div
              v-for="(plan, index) in decisionState.topPlans"
              :key="plan.agent"
              class="result-item"
              :class="{ top: index === 0 }"
            >
              <div class="result-header">
                <span class="rank-badge" :class="{ gold: index === 0, silver: index === 1, bronze: index === 2 }">
                  {{ index === 0 ? '🥇' : index === 1 ? '🥈' : '🥉' }}
                </span>
                <span class="result-agent">{{ getAgentName(plan.agent) }} 专家</span>
                <span class="vote-badge" :class="{ winner: index === 0 }">
                  🗳️ {{ plan.vote_count || 0 }} 票
                </span>
                <span class="result-score" v-if="plan.total_score !== undefined">
                  {{ plan.total_score.toFixed(1) }}分
                </span>
              </div>
              <div v-if="plan.voted_by && plan.voted_by.length" class="voted-by-row">
                <span class="voted-by-label">支持：</span>
                <span
                  v-for="voter in plan.voted_by"
                  :key="voter"
                  class="voter-chip"
                >
                  {{ getAgentName(voter) }}
                </span>
              </div>

              <div class="result-content">
                <div class="plan-scroll-container">
                  <div class="plan-text markdown-content" v-html="renderMarkdown(plan.plan)"></div>
                </div>
              </div>

              <div class="score-breakdown">
                <div class="score-item">
                  <span class="score-label">效率</span>
                  <div class="score-bar">
                    <div class="score-fill" :style="{ width: plan.scores.efficiency + '%' }"></div>
                  </div>
                  <span class="score-value">{{ plan.scores.efficiency }}</span>
                </div>
                <div class="score-item">
                  <span class="score-label">安全</span>
                  <div class="score-bar">
                    <div class="score-fill safety" :style="{ width: plan.scores.safety + '%' }"></div>
                  </div>
                  <span class="score-value">{{ plan.scores.safety }}</span>
                </div>
                <div class="score-item">
                  <span class="score-label">成本</span>
                  <div class="score-bar">
                    <div class="score-fill cost" :style="{ width: plan.scores.cost + '%' }"></div>
                  </div>
                  <span class="score-value">{{ plan.scores.cost }}</span>
                </div>
                <div class="score-item">
                  <span class="score-label">合规</span>
                  <div class="score-bar">
                    <div class="score-fill compliance" :style="{ width: plan.scores.compliance + '%' }"></div>
                  </div>
                  <span class="score-value">{{ plan.scores.compliance }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 票数统计 -->
          <div v-if="Object.keys(decisionState.votes).length > 0" class="vote-detail-card">
            <h4>
              <span class="icon">🗳️</span>
              票数统计
            </h4>
            <div class="vote-bars">
              <div
                v-for="(count, agent) in decisionState.voteTally"
                :key="agent"
                class="vote-bar-row"
              >
                <span class="vote-bar-label">
                  <span class="agent-icon">{{ getAgentIcon(agent) }}</span>
                  {{ getAgentName(agent) }}
                </span>
                <div class="vote-bar-track">
                  <div
                    class="vote-bar-fill"
                    :style="{ width: getVoteBarWidth(count) + '%' }"
                    :class="{ winner: isTopVoted(agent) }"
                  ></div>
                </div>
                <span class="vote-bar-count">{{ count }} 票</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 失败状态 -->
        <div v-else-if="isFailed" class="card error-indicator">
          <div class="error-icon">❌</div>
          <p>决策执行失败</p>
          <p class="error-msg">{{ decisionState.error }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { marked } from 'marked'
import { 
  decisionState, 
  isRunning, 
  isCompleted, 
  isFailed,
  startNewDecision, 
  fetchDecisionHistory, 
  fetchDecisionResult,
  checkApiStatus,
  resetDecisionState
} from '../stores/decisionStore'
import { uavState } from '../stores/uavStore'
import { noFlyZoneState } from '../stores/noFlyZoneStore'
import { airspaceState } from '../stores/airspaceStore'

// 配置 marked
marked.setOptions({
  breaks: true,
  gfm: true
})

// 场景输入
const scenario = ref('')
const activeContextTab = ref('uav')
const chatContainer = ref(null)

// 快捷模板
const templates = [
  {
    name: '急救任务',
    icon: '🚑',
    scenario: '急救任务：救护车需从A点（东经116.3, 北纬39.9）快速到达B点医院（东经116.5, 北纬39.95）。沿途有城市快速路和低空无人机航线。需要调度无人机进行交通疏导和现场侦察。'
  },
  {
    name: '事故处理',
    icon: '🚨',
    scenario: '交通事故处理：快速路K12+300处发生两车追尾事故，占用最左侧车道，预计处置时间30分钟。需要无人机进行事故勘察、交通疏导和路况播报。'
  },
  {
    name: '大型活动',
    icon: '🎭',
    scenario: '大型活动保障：某广场举办万人演唱会，需要无人机进行人群监控、安全巡逻和应急保障。周边有政府机关禁飞区，需合理规划航线。'
  }
]

// 计算属性
const canStart = computed(() => {
  return scenario.value.trim().length > 10 && decisionState.apiOnline && !isRunning.value
})

const currentPhase = computed(() => decisionState.currentPhase)
const progress = computed(() => decisionState.progress)

// 渲染 Markdown
function renderMarkdown(content) {
  if (!content) return ''
  return marked(content)
}

// 滚动到最新消息
watch(() => decisionState.messages.length, async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
})

// 方法
function applyTemplate(tpl) {
  scenario.value = tpl.scenario
}

function refreshContext() {
  console.log('[Decision] 刷新上下文数据')
}

function getMissionText(state) {
  const map = {
    standby: '待命',
    mission: '任务中',
    returning: '返航',
    landing: '降落'
  }
  return map[state] || state
}

function getLevelText(level) {
  const map = {
    'no-fly': '禁飞',
    'restricted': '限飞',
    'notice': '关注'
  }
  return map[level] || level
}

function getAgentName(agent) {
  const map = {
    'Efficiency': '效率型',
    'Safety': '安全型',
    'Cost': '成本型',
    'Compliance': '合规型'
  }
  return map[agent] || agent
}

function getAgentIcon(agent) {
  const map = {
    'Efficiency': '⚡',
    'Safety': '🛡️',
    'Cost': '💰',
    'Compliance': '📋'
  }
  return map[agent] || '🤖'
}

function getVoteBarWidth(count) {
  if (!count || count <= 0) return 0
  const max = Math.max(...Object.values(decisionState.voteTally || { 0: 0 }))
  if (max <= 0) return 0
  return Math.max(8, (count / max) * 100)  // 至少 8% 让 0 票时仍可见
}

function isTopVoted(agent) {
  const tally = decisionState.voteTally || {}
  if (Object.keys(tally).length === 0) return false
  const max = Math.max(...Object.values(tally))
  return tally[agent] === max && max > 0
}

function getAgentClass(agent) {
  const map = {
    'Efficiency': 'efficiency',
    'Safety': 'safety',
    'Cost': 'cost',
    'Compliance': 'compliance'
  }
  return map[agent] || ''
}

function formatTime(timeStr) {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

async function handleStartDecision() {
  if (!canStart.value) return
  
  const contextData = {
    uav_data: buildUavData(),
    no_fly_zones: buildNoFlyZoneData(),
    weather_data: buildWeatherData()
  }
  
  try {
    await startNewDecision(scenario.value, contextData)
  } catch (error) {
    console.error('[Decision] 启动失败:', error)
  }
}

function buildUavData() {
  if (uavState.items.length === 0) {
    return '暂无无人机数据'
  }
  
  return uavState.items.map(uav => 
    `无人机 ${uav.uav_id}：高度${uav.alt_relative}m，速度${uav.ground_speed}m/s，` +
    `电量${uav.battery_percent}%，状态：${getMissionText(uav.current_mission_state)}，` +
    `位置：(${uav.longitude.toFixed(4)}, ${uav.latitude.toFixed(4)})`
  ).join('\n')
}

function buildNoFlyZoneData() {
  if (noFlyZoneState.zones.length === 0) {
    return '暂无禁飞区数据'
  }
  
  return noFlyZoneState.zones.map(zone =>
    `${zone.name}：${getLevelText(zone.level)}，原因：${zone.reason || '未说明'}`
  ).join('\n')
}

function buildWeatherData() {
  if (!airspaceState.weather) {
    return '暂无天气数据'
  }
  
  return `天气：${airspaceState.weather.condition || '未知'}，` +
    `气温：${airspaceState.weather?.temperature || '--'}°C，` +
    `风力：${airspaceState.weather?.windLevel || '--'}级，` +
    `能见度：${airspaceState.weather?.visibility || '--'}km`
}

async function loadHistoryItem(item) {
  try {
    await fetchDecisionResult(item.id)
  } catch (error) {
    console.error('[Decision] 加载历史失败:', error)
  }
}

onMounted(async () => {
  await checkApiStatus()
  await fetchDecisionHistory()
})

onUnmounted(() => {
})
</script>

<style scoped>
.decision-panel {
  padding: 24px;
  height: 100vh;
  overflow: hidden;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
}

.page-header {
  margin-bottom: 16px;
}

.page-header h2 {
  font-size: 28px;
  color: var(--text-main, #1a1a2e);
  margin: 0 0 8px 0;
}

.subtitle {
  color: var(--text-subtle, #6b7280);
  margin: 0;
}

.panel-grid {
  display: grid;
  grid-template-columns: 1fr 1fr 1.5fr;
  gap: 20px;
  align-items: stretch;
  height: 80vh;
  transition: grid-template-columns 0.4s ease;
}

.panel-grid > * {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

/* 决策运行中：v-if 移除 input-section 后，grid 重排为 2 列
   - 流程 (process-section) 固定 20%
   - 辩论/优选 (result-section) 占满剩余空间（实际约 78%） */
.panel-grid.input-collapsed {
  grid-template-columns: 20% 1fr;
}

/* 卡片样式 */
.card {
  background: rgba(255, 255, 255, 0.97);
  border-radius: 20px;
  padding: 16px 18px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.card h3 {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  color: var(--text-main, #1a1a2e);
  margin: 0 0 10px 0;
}

.card h3 .icon {
  font-size: 18px;
}

/* 聊天气泡样式 */
.chat-card {
  display: flex;
  flex-direction: column;
  max-height: 80vh;
  min-height: 0;
  overflow: hidden;
}

.live-badge {
  margin-left: auto;
  padding: 2px 8px;
  background: #fee2e2;
  color: #dc2626;
  border-radius: 10px;
  font-size: 11px;
  animation: pulse-red 1.5s infinite;
}

@keyframes pulse-red {
  0%, 100% { background: #fee2e2; }
  50% { background: #fecaca; }
}

.chat-container {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  background: #f8fafc;
  border-radius: 12px;
  min-height: 0;
}

.chat-message {
  margin-bottom: 16px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

/* 系统消息 */
.system-msg {
  text-align: center;
  color: #6b7280;
  font-size: 12px;
  padding: 8px;
  background: rgba(107, 114, 128, 0.1);
  border-radius: 8px;
}

/* 辩论开始消息 */
.debate-start-msg {
  text-align: center;
  color: #8b5cf6;
  font-size: 12px;
  padding: 6px 12px;
  background: rgba(139, 92, 246, 0.1);
  border-radius: 8px;
}

.agent-tag {
  font-weight: 600;
}

/* 智能体消息 */
.agent-msg {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.msg-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 4px;
}

.msg-avatar {
  font-size: 16px;
}

.msg-name {
  font-size: 12px;
  font-weight: 500;
  color: #374151;
}

.msg-time {
  font-size: 10px;
  color: #9ca3af;
}

.msg-bubble {
  background: white;
  border-radius: 16px;
  padding: 12px 16px;
  max-width: 90%;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  border: 1px solid #e5e7eb;
}

.msg-content {
  font-size: 13px;
  line-height: 1.6;
  color: #1f2937;
}

/* 智能体颜色 */
.agent-msg.efficiency .msg-bubble { border-left: 3px solid #f59e0b; }
.agent-msg.safety .msg-bubble { border-left: 3px solid #10b981; }
.agent-msg.cost .msg-bubble { border-left: 3px solid #3b82f6; }
.agent-msg.compliance .msg-bubble { border-left: 3px solid #8b5cf6; }

/* Markdown 内容样式 */
.markdown-content {
  word-wrap: break-word;
  overflow-wrap: break-word;
}

.markdown-content :deep(h1),
.markdown-content :deep(h2),
.markdown-content :deep(h3) {
  margin: 0.5em 0;
  font-weight: 600;
}

.markdown-content :deep(p) {
  margin: 0.5em 0;
}

.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 0.5em 0;
  padding-left: 1.5em;
}

.markdown-content :deep(li) {
  margin: 0.25em 0;
}

.markdown-content :deep(code) {
  background: #f3f4f6;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.9em;
}

.markdown-content :deep(pre) {
  background: #1f2937;
  color: #e5e7eb;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
}

.markdown-content :deep(pre code) {
  background: transparent;
  padding: 0;
}

.markdown-content :deep(strong) {
  color: #1f2937;
  font-weight: 600;
}

/* 刷新按钮 */
.refresh-btn {
  margin-left: auto;
  padding: 4px 10px;
  border-radius: 8px;
  border: 1px solid rgba(48, 113, 242, 0.3);
  background: transparent;
  color: #3071f2;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.refresh-btn:hover {
  background: rgba(48, 113, 242, 0.1);
}

/* 场景输入 */
.scenario-card textarea {
  width: 100%;
  min-height: 140px;
  padding: 12px;
  border: 1px solid rgba(109, 144, 201, 0.24);
  border-radius: 12px;
  font-family: inherit;
  font-size: 14px;
  resize: vertical;
  transition: border-color 0.2s;
}

.scenario-card textarea:focus {
  outline: none;
  border-color: rgba(48, 113, 242, 0.5);
}

.templates {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  flex-wrap: wrap;
}

.template-btn {
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid rgba(48, 113, 242, 0.3);
  background: transparent;
  color: #3071f2;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.template-btn:hover:not(:disabled) {
  background: rgba(48, 113, 242, 0.1);
}

.template-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 上下文 */
.context-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
}

.context-tabs .tab {
  padding: 6px 12px;
  border: none;
  background: transparent;
  color: var(--text-subtle, #6b7280);
  font-size: 13px;
  cursor: pointer;
  border-radius: 8px;
  transition: all 0.2s;
}

.context-tabs .tab.active {
  background: rgba(48, 113, 242, 0.1);
  color: #3071f2;
}

.context-content {
  min-height: 120px;
}

.context-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.context-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f8fafc;
  border-radius: 8px;
  font-size: 12px;
}

.context-item .item-id {
  font-weight: 500;
  color: var(--text-main, #1a1a2e);
}

.context-item .item-status {
  color: var(--text-subtle, #6b7280);
}

.context-item .item-battery {
  margin-left: auto;
  color: #10b981;
}

.context-item .item-battery.low {
  color: #ef4444;
}

.context-item .item-level {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
}

.context-item .item-level.no-fly {
  background: #fee2e2;
  color: #dc2626;
}

.context-item .item-level.restricted {
  background: #fef3c7;
  color: #d97706;
}

.context-item .item-level.notice {
  background: #dbeafe;
  color: #2563eb;
}

.context-more {
  font-size: 12px;
  color: var(--text-subtle, #6b7280);
  text-align: center;
  padding: 8px;
}

.context-weather {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.weather-item {
  padding: 8px 12px;
  background: #f8fafc;
  border-radius: 8px;
  display: flex;
  justify-content: space-between;
  font-size: 12px;
}

.weather-label {
  color: var(--text-subtle, #6b7280);
}

.weather-value {
  font-weight: 500;
  color: var(--text-main, #1a1a2e);
}

/* 启动按钮 */
.start-btn {
  width: 100%;
  padding: 14px;
  border: none;
  border-radius: 12px;
  background: linear-gradient(135deg, #3071f2 0%, #1e5bd7 100%);
  color: white;
  font-size: 16px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  margin-top: 16px;
}

.start-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(48, 113, 242, 0.3);
}

.start-btn:disabled {
  background: #d1d5db;
  cursor: not-allowed;
}

.start-btn.running {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
}

.api-status {
  text-align: center;
  font-size: 12px;
  color: #10b981;
  margin-top: 12px;
}

.api-status.offline {
  color: #ef4444;
}

/* 输入区域 */
.input-section {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}
.input-section .scenario-card,
.input-section .context-card {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

/* 流程展示 */
.process-section {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow-y: auto;
}

.process-card {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}
.history-card {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.process-flow {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.phase {
  padding: 8px 10px;
  background: #f8fafc;
  border-radius: 10px;
  border: 2px solid transparent;
  transition: all 0.3s;
}

.phase.active {
  border-color: rgba(48, 113, 242, 0.3);
  background: rgba(48, 113, 242, 0.05);
}

.phase-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.phase-num {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #e5e7eb;
  color: #6b7280;
  font-size: 11px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.phase.active .phase-num {
  background: #3071f2;
  color: white;
}

.phase-title {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-main, #1a1a2e);
}

.agents-row {
  display: flex;
  justify-content: space-around;
  align-items: center;
  gap: 4px;
  padding: 0 4px;
}

.agent-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  background: white;
  border-radius: 999px;
  font-size: 11px;
  opacity: 0.55;
  transition: all 0.3s;
  white-space: nowrap;
}

.agent-badge.done {
  opacity: 1;
  background: #ecfdf5;
}

.agent-badge.active {
  opacity: 1;
  animation: pulse 1.5s infinite;
}

.agent-icon {
  font-size: 18px;
}

.agent-name {
  color: var(--text-main, #1a1a2e);
}

.connector {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 14px;
  margin: auto 40px;
  transition: all 0.3s;
}

.connector .arrow {
  font-size: 14px;
  color: #d1d5db;
  transition: all 0.3s;
}

.connector.active .arrow {
  color: #3071f2;
  transform: scale(1.2);
}

.weights-info {
  display: flex;
  justify-content: space-around;
  font-size: 10px;
  color: var(--text-subtle, #6b7280);
  padding: 0 4px;
}

@keyframes pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.05); }
}

/* 历史记录 */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 220px;
  overflow-y: auto;
  padding-right: 4px;
}

.history-item {
  padding: 8px 10px;
  background: #f8fafc;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.history-item:hover {
  background: rgba(48, 113, 242, 0.1);
}

.history-scenario {
  font-size: 12px;
  color: var(--text-main, #1a1a2e);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 4px;
}

.history-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
}

.history-status {
  padding: 2px 6px;
  border-radius: 4px;
}

.history-status.completed {
  background: #d1fae5;
  color: #059669;
}

.history-status.running {
  background: #dbeafe;
  color: #2563eb;
}

.history-status.failed {
  background: #fee2e2;
  color: #dc2626;
}

.history-time {
  color: var(--text-subtle, #6b7280);
}

.loading, .empty {
  text-align: center;
  padding: 24px;
  color: var(--text-subtle, #6b7280);
  font-size: 13px;
}

/* 结果展示 */
.result-section {
  height: 100%;
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}

.idle-indicator,
.error-indicator {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 200px;
  text-align: center;
  color: var(--text-subtle, #6b7280);
}

/* 紧凑的空闲态提示（不撑高到屏幕底） */
.idle-hint {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 20px;
  background: rgba(48, 113, 242, 0.04);
  border: 1px dashed rgba(48, 113, 242, 0.3);
  border-radius: 14px;
  color: var(--text-subtle, #6b7280);
  font-size: 14px;
}
.idle-hint .idle-icon {
  font-size: 24px;
  flex-shrink: 0;
}
.idle-hint p {
  margin: 0;
  line-height: 1.5;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid #e5e7eb;
  border-top-color: #3071f2;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 12px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.idle-icon {
  font-size: 48px;
  margin-bottom: 12px;
}

.error-icon {
  font-size: 48px;
  margin-bottom: 12px;
}

.error-msg {
  color: #ef4444;
  font-size: 12px;
  margin-top: 8px;
}

/* 优选方案卡片：强制 80vh，超出内部滚动 */
.result-card {
  height: 80vh;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

/* 优选方案列表：撑满 result-card 剩余空间 */
.result-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}

.result-item {
  background: #f8fafc;
  border-radius: 12px;
  padding: 16px;
  border: 1px solid #e5e7eb;
}

.result-item.top {
  background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
  border-color: #f59e0b;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.rank-badge {
  font-size: 20px;
}

.result-agent {
  font-weight: 600;
  color: #1f2937;
}

.result-score {
  margin-left: auto;
  font-weight: 700;
  color: #3071f2;
  font-size: 18px;
}

.vote-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  background: rgba(99, 102, 241, 0.12);
  color: #4f46e5;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  margin-left: 8px;
}
.vote-badge.winner {
  background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%);
  color: #fff;
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.35);
}

.voted-by-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 10px;
  padding: 8px 12px;
  background: rgba(99, 102, 241, 0.05);
  border-radius: 8px;
  font-size: 13px;
  color: var(--text-subtle, #6b7280);
}
.voted-by-label {
  font-weight: 500;
}
.voter-chip {
  display: inline-block;
  padding: 2px 8px;
  background: rgba(99, 102, 241, 0.15);
  color: #4f46e5;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
}

.vote-detail-card {
  margin-top: 16px;
  padding: 16px 18px;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.05) 0%, rgba(139, 92, 246, 0.05) 100%);
  border: 1px solid rgba(99, 102, 241, 0.2);
  border-radius: 14px;
}
.vote-detail-card h4 {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 15px;
  color: var(--navy, #143259);
  margin: 0 0 12px;
}
.vote-tally-title {
  margin-top: 18px !important;
}

.vote-matrix {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 8px;
}
.vote-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: white;
  border-radius: 10px;
  font-size: 14px;
  border: 1px solid rgba(0, 0, 0, 0.04);
}
.vote-row.vote-header {
  background: transparent;
  border: none;
  color: var(--text-subtle, #6b7280);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding: 4px 12px;
}
.vote-voter, .vote-target {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.vote-voter {
  min-width: 90px;
  color: var(--text-subtle, #6b7280);
}
.vote-arrow {
  color: #4f46e5;
  font-weight: 700;
  font-size: 16px;
}
.vote-target strong {
  color: var(--navy, #143259);
}

.vote-bars {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.vote-bar-row {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
}
.vote-bar-label {
  min-width: 80px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--text-subtle, #6b7280);
  font-weight: 500;
}
.vote-bar-track {
  flex: 1;
  height: 22px;
  background: rgba(99, 102, 241, 0.08);
  border-radius: 11px;
  overflow: hidden;
}
.vote-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #6366f1 0%, #8b5cf6 100%);
  border-radius: 11px;
  transition: width 0.5s ease;
}
.vote-bar-fill.winner {
  background: linear-gradient(90deg, #fbbf24 0%, #f59e0b 100%);
  box-shadow: 0 0 12px rgba(245, 158, 11, 0.4);
}
.vote-bar-count {
  min-width: 60px;
  text-align: right;
  font-weight: 600;
  color: var(--text-main, #143259);
  font-variant-numeric: tabular-nums;
}

.result-content {
  margin-bottom: 12px;
}

/* 方案内容容器（不限制高度，让 result-card 内部统一滚动） */
.plan-scroll-container {
  padding: 12px;
  background: white;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
  overflow: visible;
}

.plan-text {
  font-size: 13px;
  line-height: 1.6;
}

/* 评分条 */
.score-breakdown {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.score-label {
  width: 32px;
  color: #6b7280;
}

.score-bar {
  flex: 1;
  height: 6px;
  background: #e5e7eb;
  border-radius: 3px;
  overflow: hidden;
}

.score-fill {
  height: 100%;
  background: #f59e0b;
  border-radius: 3px;
  transition: width 0.5s ease;
}

.score-fill.safety {
  background: #10b981;
}

.score-fill.cost {
  background: #3b82f6;
}

.score-fill.compliance {
  background: #8b5cf6;
}

.score-value {
  width: 24px;
  text-align: right;
  font-weight: 500;
  color: #374151;
}

/* === 决策运行态：左栏折叠 + 辩论过程撑开 === */
.input-section {
  overflow: hidden;
  transition: opacity 0.3s ease;
}
.panel-grid.input-collapsed .input-section {
  opacity: 0;
  pointer-events: none;
}
</style>
