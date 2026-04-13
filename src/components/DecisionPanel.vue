<template>
  <div class="decision-panel">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>多智能体决策引擎</h2>
      <p class="subtitle">融合四种专家视角，协同推演最优方案</p>
    </div>

    <div class="panel-grid">
      <!-- 左侧：输入区域 -->
      <div class="input-section">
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
            <div class="connector" :class="{ active: currentPhase === 'debate' || isCompleted }"></div>
            
            <!-- 阶段 2: 辩论修订 -->
            <div class="phase" :class="{ active: currentPhase === 'debate' || isCompleted }">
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
            <div class="connector" :class="{ active: currentPhase === 'evaluation' || isCompleted }"></div>
            
            <!-- 阶段 3: 评估排序 -->
            <div class="phase" :class="{ active: currentPhase === 'evaluation' || isCompleted }">
              <div class="phase-header">
                <span class="phase-num">3</span>
                <span class="phase-title">加权评估与排序</span>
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
        <div class="card result-card">
          <h3>
            <span class="icon">🏆</span>
            优选方案
          </h3>
          
          <!-- 运行中状态 -->
          <div v-if="isRunning" class="running-indicator">
            <div class="spinner"></div>
            <p>智能体正在协作推演...</p>
            <p class="hint">请稍候，结果将实时更新</p>
          </div>
          
          <!-- 空闲状态 -->
          <div v-else-if="!isCompleted && !isFailed" class="idle-indicator">
            <div class="idle-icon">🤖</div>
            <p>配置场景后点击"启动决策"</p>
          </div>
          
          <!-- 失败状态 -->
          <div v-else-if="isFailed" class="error-indicator">
            <div class="error-icon">❌</div>
            <p>决策执行失败</p>
            <p class="error-msg">{{ decisionState.error }}</p>
          </div>
          
          <!-- 结果列表 -->
          <div v-else class="result-list">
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
                <span class="result-score">{{ plan.total_score.toFixed(1) }}</span>
              </div>
              
              <div class="result-content">
                <pre class="plan-text">{{ plan.plan }}</pre>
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
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, reactive } from 'vue'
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

// 场景输入
const scenario = ref('')
const activeContextTab = ref('uav')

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

// 方法
function applyTemplate(tpl) {
  scenario.value = tpl.scenario
}

function refreshContext() {
  // 刷新上下文数据（实际从 store 获取最新数据）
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
  
  // 构建上下文数据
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

// 生命周期
onMounted(async () => {
  // 检查 API 状态
  await checkApiStatus()
  
  // 加载历史记录
  await fetchDecisionHistory()
})

onUnmounted(() => {
  // 清理（如果需要）
})
</script>

<style scoped>
.decision-panel {
  padding: 24px;
  height: 100%;
  overflow-y: auto;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
}

.page-header {
  margin-bottom: 24px;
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
  grid-template-columns: 1fr 1fr 1.2fr;
  gap: 20px;
  min-height: calc(100vh - 180px);
}

/* 卡片样式 */
.card {
  background: rgba(255, 255, 255, 0.97);
  border-radius: 20px;
  padding: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.card h3 {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  color: var(--text-main, #1a1a2e);
  margin: 0 0 16px 0;
}

.card h3 .icon {
  font-size: 18px;
}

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

/* 流程展示 */
.process-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.process-flow {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.phase {
  padding: 12px;
  background: #f8fafc;
  border-radius: 12px;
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
  gap: 10px;
  margin-bottom: 10px;
}

.phase-num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #e5e7eb;
  color: #6b7280;
  font-size: 12px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}

.phase.active .phase-num {
  background: #3071f2;
  color: white;
}

.phase-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-main, #1a1a2e);
}

.agents-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.agent-badge {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px 4px;
  background: white;
  border-radius: 8px;
  font-size: 11px;
  opacity: 0.6;
  transition: all 0.3s;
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
  height: 16px;
  margin: 0 40px;
  border-left: 2px dashed #d1d5db;
  transition: all 0.3s;
}

.connector.active {
  border-left-color: #3071f2;
  background: linear-gradient(to bottom, rgba(48, 113, 242, 0.1), transparent);
}

.weights-info {
  display: flex;
  justify-content: space-around;
  font-size: 11px;
  color: var(--text-subtle, #6b7280);
}

@keyframes pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.05); }
}

/* 历史记录 */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.history-item {
  padding: 10px 12px;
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
  margin-bottom: 6px;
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
  height: fit-content;
}

.running-indicator,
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
  font-size: 12px;
  color: #ef4444;
  max-width: 200px;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.result-item {
  padding: 14px;
  background: #f8fafc;
  border-radius: 12px;
  border: 2px solid transparent;
}

.result-item.top {
  border-color: #fbbf24;
  background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
}

.result-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.rank-badge {
  font-size: 20px;
}

.result-agent {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-main, #1a1a2e);
}

.result-score {
  margin-left: auto;
  font-size: 18px;
  font-weight: 600;
  color: #3071f2;
}

.result-content {
  margin-bottom: 10px;
}

.plan-text {
  font-size: 12px;
  color: var(--text-main, #1a1a2e);
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;
  font-family: inherit;
  max-height: 80px;
  overflow: hidden;
}

.score-breakdown {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
}

.score-label {
  width: 28px;
  color: var(--text-subtle, #6b7280);
}

.score-bar {
  flex: 1;
  height: 4px;
  background: #e5e7eb;
  border-radius: 2px;
  overflow: hidden;
}

.score-fill {
  height: 100%;
  background: #3071f2;
  border-radius: 2px;
  transition: width 0.3s;
}

.score-fill.safety {
  background: #10b981;
}

.score-fill.cost {
  background: #f59e0b;
}

.score-fill.compliance {
  background: #8b5cf6;
}

.score-value {
  width: 24px;
  text-align: right;
  color: var(--text-main, #1a1a2e);
  font-weight: 500;
}

/* 响应式 */
@media (max-width: 1200px) {
  .panel-grid {
    grid-template-columns: 1fr 1fr;
  }
  
  .result-section {
    grid-column: 1 / -1;
  }
}

@media (max-width: 768px) {
  .panel-grid {
    grid-template-columns: 1fr;
  }
  
  .decision-panel {
    padding: 16px;
  }
}
</style>
