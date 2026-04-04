import { computed, reactive } from 'vue'

const POLL_INTERVAL = Number(import.meta.env.VITE_UAV_POLL_INTERVAL || 2000)
const UAV_FEED_URL = import.meta.env.VITE_UAV_FEED_URL || '/data/uav-feed.json'

let pollTimer = null
let latestRequestId = 0

export const missionStateTextMap = {
  standby: '待命',
  mission: '任务执行',
  returning: '返航',
  landing: '降落'
}

function normalizeNumber(value, fallback = 0) {
  const number = Number(value)
  return Number.isFinite(number) ? number : fallback
}

function normalizeUav(uav) {
  return {
    ...uav,
    longitude: normalizeNumber(uav.longitude, 104.0668),
    latitude: normalizeNumber(uav.latitude, 30.5728),
    ground_speed: normalizeNumber(uav.ground_speed),
    alt_relative: normalizeNumber(uav.alt_relative),
    battery_percent: Math.max(0, Math.min(100, normalizeNumber(uav.battery_percent, 100))),
    heading: normalizeNumber(uav.heading),
    climb_rate: normalizeNumber(uav.climb_rate),
    link_quality: Math.max(0, Math.min(100, normalizeNumber(uav.link_quality, 100))),
    estimated_endurance: normalizeNumber(uav.estimated_endurance),
    detected_tags: Array.isArray(uav.detected_tags) ? uav.detected_tags : [],
    current_mission_state: uav.current_mission_state || 'standby'
  }
}

export const uavState = reactive({
  items: [],
  loading: false,
  polling: false,
  error: '',
  selectedUavId: null,
  lastUpdated: ''
})

export const selectedUav = computed(() => {
  return uavState.items.find((uav) => uav.uav_id === uavState.selectedUavId) || null
})

export const uavSummary = computed(() => {
  const missionCounts = {
    standby: 0,
    mission: 0,
    returning: 0,
    landing: 0
  }

  let batteryTotal = 0
  let lowBatteryCount = 0

  uavState.items.forEach((uav) => {
    missionCounts[uav.current_mission_state] = (missionCounts[uav.current_mission_state] || 0) + 1
    batteryTotal += uav.battery_percent
    if (uav.battery_percent <= 30) {
      lowBatteryCount += 1
    }
  })

  return {
    total: uavState.items.length,
    missionCounts,
    lowBatteryCount,
    averageBattery: uavState.items.length ? Math.round(batteryTotal / uavState.items.length) : 0
  }
})

export function selectUav(uavId) {
  uavState.selectedUavId = uavId
}

export async function fetchUavFeed() {
  const requestId = ++latestRequestId
  uavState.loading = uavState.items.length === 0

  try {
    const response = await fetch(`${UAV_FEED_URL}?t=${Date.now()}`, {
      cache: 'no-store'
    })

    if (!response.ok) {
      throw new Error(`无人机数据读取失败：${response.status}`)
    }

    const payload = await response.json()
    if (requestId !== latestRequestId) {
      return
    }

    const items = Array.isArray(payload) ? payload : payload.uavs || []
    uavState.items = items.map((uav) => normalizeUav(uav))
    uavState.lastUpdated = payload.generated_at || new Date().toISOString()
    uavState.error = ''

    if (!uavState.selectedUavId && uavState.items[0]) {
      uavState.selectedUavId = uavState.items[0].uav_id
    }
  } catch (error) {
    if (requestId !== latestRequestId) {
      return
    }

    uavState.error = error instanceof Error ? error.message : '无人机数据读取失败。'
  } finally {
    if (requestId === latestRequestId) {
      uavState.loading = false
    }
  }
}

export function startUavPolling() {
  if (pollTimer) {
    return
  }

  uavState.polling = true
  fetchUavFeed()
  pollTimer = window.setInterval(fetchUavFeed, POLL_INTERVAL)
}

export function stopUavPolling() {
  if (pollTimer) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }

  uavState.polling = false
}
