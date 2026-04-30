<template>
  <div class="flight-plan-page">
    <div class="page-container">
    <div class="page-header">
      <div>
        <h2>飞行规划</h2>
        <p>这里展示本地 JSON 轮询得到的实时无人机机群状态，可直接跳转到地图或交给 AI 分析。</p>
      </div>
      <button class="ai-button" @click="askFleetToAi">天枢分析</button>
    </div>

    <div class="summary-grid">
      <div class="summary-card">
        <span>在线无人机</span>
        <strong>{{ uavSummary.total }}</strong>
      </div>
      <div class="summary-card">
        <span>任务执行中</span>
        <strong>{{ uavSummary.missionCounts.mission }}</strong>
      </div>
      <div class="summary-card">
        <span>低电量</span>
        <strong>{{ uavSummary.lowBatteryCount }}</strong>
      </div>
      <div class="summary-card">
        <span>平均电量</span>
        <strong>{{ uavSummary.averageBattery }}%</strong>
      </div>
    </div>

    <div class="toolbar">
      <input v-model="searchQuery" type="text" placeholder="搜索编号、型号或识别标签">
      <select v-model="stateFilter">
        <option value="all">全部状态</option>
        <option value="standby">待命</option>
        <option value="mission">任务执行</option>
        <option value="returning">返航</option>
        <option value="landing">降落</option>
      </select>
      <span class="toolbar-note">{{ toolbarNote }}</span>
    </div>

    <div v-if="uavState.error" class="error-card">{{ uavState.error }}</div>

    <div class="uav-grid">
      <article v-for="uav in filteredUavs" :key="uav.uav_id" class="uav-card">
        <div class="card-header">
          <div>
            <h3>{{ uav.uav_id }}</h3>
            <p>{{ uav.uav_model }}</p>
          </div>
          <span :class="['state-pill', uav.current_mission_state]">
            {{ missionStateTextMap[uav.current_mission_state] }}
          </span>
        </div>

        <div class="telemetry-grid">
          <div>
            <span>实时位置</span>
            <strong>{{ uav.longitude.toFixed(5) }}, {{ uav.latitude.toFixed(5) }}</strong>
          </div>
          <div>
            <span>地速</span>
            <strong>{{ uav.ground_speed.toFixed(1) }} m/s</strong>
          </div>
          <div>
            <span>高度</span>
            <strong>{{ uav.alt_relative.toFixed(1) }} m</strong>
          </div>
          <div>
            <span>航向</span>
            <strong>{{ uav.heading.toFixed(0) }}°</strong>
          </div>
          <div>
            <span>电量</span>
            <strong>{{ uav.battery_percent }}%</strong>
          </div>
          <div>
            <span>链路质量</span>
            <strong>{{ uav.link_quality }}%</strong>
          </div>
          <div>
            <span>爬升率</span>
            <strong>{{ uav.climb_rate.toFixed(1) }} m/s</strong>
          </div>
          <div>
            <span>预估航时</span>
            <strong>{{ uav.estimated_endurance.toFixed(1) }} min</strong>
          </div>
        </div>

        <div class="tag-list">
          <span v-for="tag in uav.detected_tags" :key="tag">{{ tag }}</span>
        </div>

        <div class="card-footer">
          <div class="footer-note">算法版本：{{ uav.ai_modle }}</div>
          <div class="card-actions">
            <button class="ghost-button" @click="openOnMap(uav)">地图查看</button>
            <button class="primary-button" @click="askUavToAi(uav)">交给 AI</button>
          </div>
        </div>
      </article>
    </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { setAirspaceLocation } from '../stores/airspaceStore'
import { sendAiContext } from '../stores/aiStore'
import { missionStateTextMap, selectUav, uavState, uavSummary } from '../stores/uavStore'

const router = useRouter()
const searchQuery = ref('')
const stateFilter = ref('all')

const filteredUavs = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()

  return uavState.items.filter((uav) => {
    const matchesQuery = !query || [
      uav.uav_id,
      uav.uav_model,
      ...(uav.detected_tags || [])
    ].some((value) => String(value).toLowerCase().includes(query))

    const matchesState = stateFilter.value === 'all' || uav.current_mission_state === stateFilter.value

    return matchesQuery && matchesState
  })
})

const toolbarNote = computed(() => {
  if (!uavState.lastUpdated) {
    return '等待无人机数据...'
  }

  const time = new Date(uavState.lastUpdated)
  return Number.isNaN(time.getTime())
    ? `最近更新：${uavState.lastUpdated}`
    : `最近更新：${time.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}`
})

function openOnMap(uav) {
  selectUav(uav.uav_id)
  setAirspaceLocation({
    keyword: uav.uav_id,
    address: `无人机型号 ${uav.uav_model}`,
    district: missionStateTextMap[uav.current_mission_state],
    adcode: '',
    center: [uav.longitude, uav.latitude],
    source: 'uav'
  })
  router.push('/')
}

function askUavToAi(uav) {
  sendAiContext({
    type: 'uav',
    title: uav.uav_id,
    prompt: [
      `请评估无人机 ${uav.uav_id} 的当前任务状态。`,
      `型号：${uav.uav_model}`,
      `位置：${uav.longitude.toFixed(5)}, ${uav.latitude.toFixed(5)}`,
      `状态：${missionStateTextMap[uav.current_mission_state]}，电量 ${uav.battery_percent}% ，链路质量 ${uav.link_quality}% 。`,
      `识别标签：${uav.detected_tags.join('、') || '无'}`,
      '请给出是否继续执行任务、是否需要返航以及风险提醒。'
    ].join('\n')
  })
}

function askFleetToAi() {
  const missionStates = [
    `在线无人机 ${uavSummary.value.total} 架`,
    `任务执行 ${uavSummary.value.missionCounts.mission} 架`,
    `返航 ${uavSummary.value.missionCounts.returning} 架`,
    `低电量 ${uavSummary.value.lowBatteryCount} 架`,
    `平均电量 ${uavSummary.value.averageBattery}%`
  ].join('，')

  sendAiContext({
    type: 'platform',
    title: '机群总览',
    prompt: `请基于当前机群数据给出调度建议：${missionStates}。请指出可能的风险和优先调整对象。`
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

.flight-plan-page {
  height: 100%;
  padding: 26px;
  overflow-y: auto;
}

.page-header,
.toolbar,
.card-header,
.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.page-header h2 {
  font-size: 30px;
  color: var(--text-main);
}

.page-header p {
  margin-top: 8px;
  color: var(--text-subtle);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin: 22px 0;
}

.summary-card,
.uav-card,
.error-card {
  padding: 18px;
  border-radius: 22px;
  background: var(--panel-bg);
  border: 1px solid var(--panel-border);
  box-shadow: var(--panel-shadow);
}

.summary-card span,
.telemetry-grid span,
.footer-note,
.toolbar-note,
.card-header p {
  color: var(--text-subtle);
  font-size: 13px;
}

.summary-card strong {
  display: block;
  margin-top: 12px;
  font-size: 28px;
  color: var(--text-main);
}

.toolbar {
  align-items: center;
  margin-bottom: 20px;
}

.toolbar input,
.toolbar select {
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid var(--panel-border);
}

.toolbar input {
  flex: 1;
}

.toolbar-note {
  margin-left: auto;
}

.uav-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.card-header h3 {
  font-size: 22px;
  color: var(--text-main);
}

.state-pill {
  display: inline-flex;
  align-items: center;
  height: fit-content;
  padding: 8px 12px;
  border-radius: 999px;
  font-size: 12px;
}

.state-pill.standby {
  background: rgba(137, 194, 217, 0.22);
  color: var(--navy);
}

.state-pill.mission {
  background: rgba(202, 242, 201, 0.72);
  color: var(--navy);
}

.state-pill.returning {
  background: rgba(137, 194, 217, 0.22);
  color: var(--navy);
}

.state-pill.landing {
  background: rgba(20, 50, 89, 0.12);
  color: var(--navy);
}

.telemetry-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-top: 16px;
}

.telemetry-grid div {
  padding: 12px;
  border-radius: 16px;
  background: rgba(248, 251, 255, 0.92);
}

.telemetry-grid strong {
  display: block;
  margin-top: 6px;
  color: var(--text-main);
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.tag-list span {
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(137, 194, 217, 0.2);
  color: var(--navy);
  font-size: 12px;
}

.card-footer {
  align-items: center;
  margin-top: 16px;
}

.card-actions {
  display: flex;
  gap: 10px;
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

.error-card {
  margin-bottom: 16px;
  color: var(--danger);
}

@media screen and (max-width: 1100px) {
  .uav-grid,
  .summary-grid {
    grid-template-columns: 1fr;
  }
}

@media screen and (max-width: 720px) {
  .flight-plan-page {
    padding: 18px;
  }

  .page-header,
  .toolbar,
  .card-footer {
    flex-direction: column;
    align-items: stretch;
  }

  .telemetry-grid {
    grid-template-columns: 1fr;
  }
}
</style>
