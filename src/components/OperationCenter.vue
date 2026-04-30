<template>
  <div class="data-center-container">
    <div class="page-container">

      <!-- 数据中心部分 -->
      <div class="data-section">
        <div class="page-header">
          <div>
            <h2>运营中心</h2>
            <p>保留历史统计图，同时加入实时机群概览，方便和全局 AI 联动分析。</p>
          </div>
          <button class="ai-button" @click="sendPlatformSummaryToAi">天枢分析</button>
        </div>

        <div class="live-overview-grid">
          <div class="overview-card">
            <span>在线无人机</span>
            <strong>{{ uavSummary.total }}</strong>
          </div>
          <div class="overview-card">
            <span>任务执行</span>
            <strong>{{ uavSummary.missionCounts.mission }}</strong>
          </div>
          <div class="overview-card">
            <span>低电量</span>
            <strong>{{ uavSummary.lowBatteryCount }}</strong>
          </div>
          <div class="overview-card">
            <span>最近更新</span>
            <strong>{{ lastUpdatedText }}</strong>
          </div>
        </div>

        <div class="data-cards">
          <div class="data-card">
            <h3>近30日车流量</h3>
            <div class="chart-container">
              <div class="traffic-chart">
                <div
                  v-for="(data, index) in trafficData"
                  :key="index"
                  class="traffic-bar"
                  :style="{ height: data.value + '%' }"
                >
                  <span class="bar-label">{{ data.date }}</span>
                </div>
              </div>
            </div>
            <div class="data-summary">
              <p>平均日车流量: {{ averageTraffic }} 辆</p>
              <p>最高日车流量: {{ maxTraffic }} 辆</p>
            </div>
          </div>
          <div class="data-card">
            <h3>近30日事故数量</h3>
            <div class="chart-container">
              <div class="accident-chart">
                <div
                  v-for="(data, index) in accidentData"
                  :key="index"
                  class="accident-bar"
                  :style="{ height: data.value + '%' }"
                >
                  <span class="bar-label">{{ data.date }}</span>
                </div>
              </div>
            </div>
            <div class="data-summary">
              <p>平均日事故: {{ averageAccidents }} 起</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 事故告警部分 -->
      <div class="accident-section">
        <div class="page-header">
          <div>
            <h2>事故告警</h2>
            <p>事故卡片只保留事件本身，全局 AI 对话从右侧悬浮面板统一发起。</p>
          </div>
          <button class="ai-button" @click="askAllAccidentsToAi">天枢分析</button>
        </div>

        <div class="accident-grid">
          <article v-for="accident in accidents" :key="accident.id" class="accident-card">
            <div class="card-header">
              <div>
                <h3>{{ accident.location }}</h3>
                <p>{{ accident.type }} · {{ accident.time }}</p>
              </div>
              <span :class="['severity-pill', accident.severity]">{{ accident.severityText }}</span>
            </div>

            <p class="basic-info">{{ accident.basicInfo }}</p>

            <div class="detail-grid">
              <div>
                <span>事故类型</span>
                <strong>{{ accident.type }}</strong>
              </div>
              <div>
                <span>涉及车辆</span>
                <strong>{{ accident.vehicles }}</strong>
              </div>
              <div>
                <span>事故坐标</span>
                <strong>{{ accident.longitude.toFixed(4) }}, {{ accident.latitude.toFixed(4) }}</strong>
              </div>
              <div>
                <span>最近无人机</span>
                <strong>{{ getNearestUavText(accident) }}</strong>
              </div>
            </div>

            <div v-if="expandedAccidentId === accident.id" class="expanded-content">
              <p>{{ accident.details }}</p>
            </div>

            <div class="card-actions">
              <button class="ghost-button" @click="toggleDetails(accident.id)">
                {{ expandedAccidentId === accident.id ? '收起详情' : '查看详情' }}
              </button>
              <button class="ghost-button" @click="openOnMap(accident)">地图查看</button>
              <button class="primary-button" @click="askAccidentToAi(accident)">交给 AI</button>
            </div>
          </article>
        </div>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { sendAiContext } from '../stores/aiStore'
import { uavState, uavSummary } from '../stores/uavStore'
import { accidents } from '../mock/accidents'
import { setAirspaceLocation } from '../stores/airspaceStore'
import { missionStateTextMap } from '../stores/uavStore'
import { calculateDistanceMeters, formatDistance } from '../utils/geo'

const router = useRouter()
const expandedAccidentId = ref(null)

// 模拟近30天车流量数据
const trafficData = ref([
  { date: '1/3', value: 65 },
  { date: '2/3', value: 59 },
  { date: '3/3', value: 80 },
  { date: '4/3', value: 81 },
  { date: '5/3', value: 56 },
  { date: '6/3', value: 55 },
  { date: '7/3', value: 40 },
  { date: '8/3', value: 60 },
  { date: '9/3', value: 70 },
  { date: '10/3', value: 75 },
  { date: '11/3', value: 65 },
  { date: '12/3', value: 59 },
  { date: '13/3', value: 80 },
  { date: '14/3', value: 81 },
  { date: '15/3', value: 56 },
  { date: '16/3', value: 55 },
  { date: '17/3', value: 40 },
  { date: '18/3', value: 60 },
  { date: '19/3', value: 70 },
  { date: '20/3', value: 75 },
  { date: '21/3', value: 65 },
  { date: '22/3', value: 59 },
  { date: '23/3', value: 80 },
  { date: '24/3', value: 81 },
  { date: '25/3', value: 56 },
  { date: '26/3', value: 55 },
  { date: '27/3', value: 40 },
  { date: '28/3', value: 60 },
  { date: '29/3', value: 70 },
  { date: '30/3', value: 75 }
])

// 模拟近30天事故数据
const accidentData = ref([
  { date: '1/3', value: 20 },
  { date: '2/3', value: 15 },
  { date: '3/3', value: 25 },
  { date: '4/3', value: 30 },
  { date: '5/3', value: 10 },
  { date: '6/3', value: 15 },
  { date: '7/3', value: 5 },
  { date: '8/3', value: 10 },
  { date: '9/3', value: 15 },
  { date: '10/3', value: 20 },
  { date: '11/3', value: 25 },
  { date: '12/3', value: 15 },
  { date: '13/3', value: 20 },
  { date: '14/3', value: 25 },
  { date: '15/3', value: 10 },
  { date: '16/3', value: 15 },
  { date: '17/3', value: 5 },
  { date: '18/3', value: 10 },
  { date: '19/3', value: 15 },
  { date: '20/3', value: 20 },
  { date: '21/3', value: 25 },
  { date: '22/3', value: 15 },
  { date: '23/3', value: 20 },
  { date: '24/3', value: 25 },
  { date: '25/3', value: 10 },
  { date: '26/3', value: 15 },
  { date: '27/3', value: 5 },
  { date: '28/3', value: 10 },
  { date: '29/3', value: 15 },
  { date: '30/3', value: 20 }
])

// 计算平均车流量
const averageTraffic = computed(() => {
  const total = trafficData.value.reduce((sum, item) => sum + item.value, 0)
  return Math.round(total / trafficData.value.length)
})

// 计算最高车流量
const maxTraffic = computed(() => {
  return Math.max(...trafficData.value.map(item => item.value))
})

// 计算平均日事故
const averageAccidents = computed(() => {
  const total = accidentData.value.reduce((sum, item) => sum + item.value, 0)
  return (total / accidentData.value.length).toFixed(1)
})

const lastUpdatedText = computed(() => {
  if (!uavState.lastUpdated) {
    return '等待数据'
  }

  const time = new Date(uavState.lastUpdated)
  return Number.isNaN(time.getTime())
    ? uavState.lastUpdated
    : time.toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
})

function sendPlatformSummaryToAi() {
  sendAiContext({
    type: 'platform',
    title: '数据中心总览',
    prompt: [
      '请基于当前数据中心指标给出平台运行分析。',
      `实时无人机：${uavSummary.value.total} 架，任务执行 ${uavSummary.value.missionCounts.mission} 架，低电量 ${uavSummary.value.lowBatteryCount} 架。`,
      `近 30 日平均日车流量 ${averageTraffic.value} 辆，最高日车流量 ${maxTraffic.value} 辆。`,
      `近 30 日平均日事故 ${averageAccidents.value} 起。`,
      '请指出需要重点关注的运行风险和调度建议。'
    ].join('\n')
  })
}

// 事故相关函数
function toggleDetails(id) {
  expandedAccidentId.value = expandedAccidentId.value === id ? null : id
}

function getNearestUav(accident) {
  if (!uavState.items.length) {
    return null
  }

  return uavState.items.reduce((best, uav) => {
    const distance = calculateDistanceMeters([accident.longitude, accident.latitude], [uav.longitude, uav.latitude])
    if (!best || distance < best.distance) {
      return { uav, distance }
    }
    return best
  }, null)
}

function getNearestUavText(accident) {
  const nearest = getNearestUav(accident)
  if (!nearest) {
    return '等待无人机实时数据'
  }

  return `${nearest.uav.uav_id} · ${missionStateTextMap[nearest.uav.current_mission_state]} · ${formatDistance(nearest.distance)}`
}

function openOnMap(accident) {
  setAirspaceLocation({
    keyword: accident.location,
    address: accident.location,
    district: accident.type,
    adcode: '',
    center: [accident.longitude, accident.latitude],
    source: 'accident'
  })
  router.push('/')
}

function askAccidentToAi(accident) {
  const nearest = getNearestUav(accident)
  sendAiContext({
    type: 'accident',
    title: `事故 ${accident.id}`,
    prompt: [
      `请评估事故 ${accident.id} 的应急处置策略。`,
      `地点：${accident.location}`,
      `坐标：${accident.longitude.toFixed(5)}, ${accident.latitude.toFixed(5)}`,
      `等级：${accident.severityText}，类型：${accident.type}`,
      `基本情况：${accident.basicInfo}`,
      `详细情况：${accident.details}`,
      nearest
        ? `最近无人机：${nearest.uav.uav_id}，状态 ${missionStateTextMap[nearest.uav.current_mission_state]}，距离 ${formatDistance(nearest.distance)}。`
        : '暂无无人机实时数据。',
      '请给出无人机调度建议、地面联动建议和风险提醒。'
    ].join('\n')
  })
}

function askAllAccidentsToAi() {
  const summary = accidents
    .map((accident) => `${accident.location}（${accident.type}，${accident.severityText}）`)
    .join('；')

  sendAiContext({
    type: 'platform',
    title: '事故总览',
    prompt: `请基于当前事故态势给出优先级建议：${summary}。请指出哪些事故应优先分配无人机与地面资源。`
  })
}
</script>

<style scoped>
.page-container {
  width: 70%;
  margin: 0 auto;
}

.ai-button {
  padding: 16px 20px;
  border-radius: 16px;
  background: #3b82f6;
  color: #ffffff;
  font-size: 16px;
  border: none;
  cursor: pointer;
  transition: background 0.2s ease;
}

.ai-button:hover {
  background: #2563eb;
}

.data-center-container {
  width: 100%;
  height: 100%;
  padding: 26px;
  overflow-y: auto;
}

.data-section,
.accident-section {
  margin-bottom: 40px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 22px;
}

.page-header h2 {
  font-size: 30px;
  color: var(--text-main);
}

.page-header p {
  margin-top: 8px;
  color: var(--text-subtle);
}

.live-overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 22px;
}

.overview-card {
  background-color: var(--panel-bg);
  border-radius: 22px;
  border: 1px solid var(--panel-border);
  box-shadow: var(--panel-shadow);
  padding: 18px;
}

.overview-card span {
  font-size: 13px;
  color: var(--text-subtle);
}

.overview-card strong {
  display: block;
  margin-top: 12px;
  font-size: 26px;
  color: var(--text-main);
}

.data-cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 22px;
}

.data-card {
  background-color: var(--panel-bg);
  border-radius: 22px;
  border: 1px solid var(--panel-border);
  box-shadow: var(--panel-shadow);
  padding: 20px;
}

.data-card h3 {
  color: var(--text-main);
  margin-bottom: 15px;
  font-size: 18px;
}

.chart-container {
  height: 150px;
  margin-bottom: 15px;
}

.traffic-chart {
  display: flex;
  align-items: flex-end;
  height: 100%;
  gap: 5px;
  padding-bottom: 20px;
  position: relative;
}

.accident-chart {
  display: flex;
  align-items: flex-end;
  height: 100%;
  gap: 5px;
  padding-bottom: 20px;
  position: relative;
}

.traffic-bar {
  flex: 1;
  background-color: #3b82f6;
  border-radius: 4px 4px 0 0;
  position: relative;
  transition: height 0.5s ease;
}

.accident-bar {
  flex: 1;
  background-color: #ef4444;
  border-radius: 4px 4px 0 0;
  position: relative;
  transition: height 0.5s ease;
}

.bar-label {
  position: absolute;
  bottom: -20px;
  left: 0;
  right: 0;
  text-align: center;
  font-size: 10px;
  color: #666;
  transform: rotate(-45deg);
  transform-origin: center;
}

.data-summary {
  display: flex;
  justify-content: space-between;
  padding-top: 10px;
  border-top: 1px solid #e5e7eb;
}

.data-summary p {
  font-size: 14px;
  color: var(--text-subtle);
  margin: 0;
}

.accident-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.accident-card {
  padding: 18px;
  border-radius: 22px;
  background: var(--panel-bg);
  border: 1px solid var(--panel-border);
  box-shadow: var(--panel-shadow);
}

.card-header,
.card-actions {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.card-header h3 {
  color: var(--text-main);
}

.card-header p,
.basic-info,
.detail-grid span,
.expanded-content p {
  color: var(--text-subtle);
}

.severity-pill {
  display: inline-flex;
  align-items: center;
  height: fit-content;
  padding: 8px 12px;
  border-radius: 999px;
  font-size: 12px;
}

.severity-pill.high {
  background: rgba(20, 50, 89, 0.12);
  color: var(--navy);
}

.severity-pill.medium {
  background: rgba(48, 113, 242, 0.14);
  color: var(--navy);
}

.severity-pill.low {
  background: rgba(202, 242, 201, 0.72);
  color: var(--navy);
}

.basic-info {
  margin-top: 14px;
  line-height: 1.6;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-top: 16px;
}

.detail-grid div,
.expanded-content {
  padding: 12px;
  border-radius: 16px;
  background: rgba(248, 251, 255, 0.92);
}

.detail-grid strong {
  display: block;
  margin-top: 6px;
  color: var(--text-main);
}

.expanded-content {
  margin-top: 14px;
}

.card-actions {
  margin-top: 16px;
}

.primary-button,
.ghost-button {
  padding: 10px 14px;
  border-radius: 14px;
}

.primary-button {
  background: var(--accent-gradient);
  color: #ffffff;
}

.ghost-button {
  background: rgba(16, 35, 63, 0.06);
  color: var(--text-main);
}

@media screen and (max-width: 768px) {
  .data-center-container {
    padding: 18px;
  }

  .page-header {
    flex-direction: column;
  }

  .live-overview-grid,
  .data-cards,
  .accident-grid {
    grid-template-columns: 1fr;
  }

  .chart-container {
    height: 120px;
  }

  .bar-label {
    font-size: 8px;
  }

  .page-header,
  .card-actions,
  .card-header {
    flex-direction: column;
  }

  .detail-grid {
    grid-template-columns: 1fr;
  }
}
</style>
