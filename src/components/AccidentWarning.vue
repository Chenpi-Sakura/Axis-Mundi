<template>
  <div class="accident-page">
    <div class="page-header">
      <div>
        <h2>事故告警</h2>
        <p>事故卡片只保留事件本身，全局 AI 对话从右侧悬浮面板统一发起。</p>
      </div>
      <button class="primary-button" @click="askAllAccidentsToAi">请 AI 总览事故态势</button>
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
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { accidents } from '../mock/accidents'
import { setAirspaceLocation } from '../stores/airspaceStore'
import { sendAiContext } from '../stores/aiStore'
import { missionStateTextMap, uavState } from '../stores/uavStore'
import { calculateDistanceMeters, formatDistance } from '../utils/geo'

const router = useRouter()
const expandedAccidentId = ref(null)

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
.accident-page {
  height: 100%;
  padding: 26px;
  overflow-y: auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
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

@media screen and (max-width: 980px) {
  .accident-grid {
    grid-template-columns: 1fr;
  }
}

@media screen and (max-width: 720px) {
  .accident-page {
    padding: 18px;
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
