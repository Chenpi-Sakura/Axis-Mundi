import { computed, reactive } from 'vue'
import { buildMockWeather } from '../mock/weather'
import { noFlyZoneState } from './noFlyZoneStore'
import { calculateDistanceMeters, formatDistance, getPolygonCenter, isPointInPolygon } from '../utils/geo'

function buildRelatedZones(location) {
  if (!location?.center) {
    return []
  }

  return noFlyZoneState.zones
    .filter((zone) => zone.active)
    .map((zone) => {
      const center = getPolygonCenter(zone.polygon)
      const distance = calculateDistanceMeters(location.center, center)
      const containsPoint = isPointInPolygon(location.center, zone.polygon)

      return {
        ...zone,
        distance,
        containsPoint,
        distanceText: containsPoint ? '覆盖当前地点' : formatDistance(distance)
      }
    })
    .filter((zone) => zone.containsPoint || zone.distance <= 5000)
    .sort((left, right) => {
      if (left.containsPoint && !right.containsPoint) {
        return -1
      }

      if (!left.containsPoint && right.containsPoint) {
        return 1
      }

      return left.distance - right.distance
    })
}

export const airspaceState = reactive({
  keyword: '',
  loading: false,
  error: '',
  location: null,
  weather: null
})

export const relatedNoFlyZones = computed(() => buildRelatedZones(airspaceState.location))

export const airspaceAssessment = computed(() => {
  if (!airspaceState.location) {
    return {
      level: 'unknown',
      title: '尚未查询地点',
      description: '输入地点后可查看天气、附近禁飞区和飞行建议。'
    }
  }

  const matchedZones = relatedNoFlyZones.value
  const coveredZone = matchedZones.find((zone) => zone.containsPoint)

  if (!coveredZone) {
    return {
      level: 'safe',
      title: '当前地点未命中禁飞区',
      description: matchedZones.length
        ? `附近存在 ${matchedZones.length} 个需要关注的空域限制区域，飞行前仍需核验审批条件。`
        : '附近未发现已配置禁飞区，可按天气和任务级别安排飞行。'
    }
  }

  if (coveredZone.level === 'no-fly') {
    return {
      level: 'danger',
      title: `当前地点位于 ${coveredZone.name}`,
      description: '命中禁飞区，禁止直接下发飞行任务。'
    }
  }

  if (coveredZone.level === 'restricted') {
    return {
      level: 'warning',
      title: `当前地点位于 ${coveredZone.name}`,
      description: '命中限飞区，需要审批后执行任务。'
    }
  }

  return {
    level: 'notice',
    title: `当前地点位于 ${coveredZone.name}`,
    description: '当前为空域观察区，建议降低高度并持续监控。'
  }
})

export function setAirspaceKeyword(keyword) {
  airspaceState.keyword = keyword
}

export function setAirspaceLoading(loading) {
  airspaceState.loading = loading
}

export function setAirspaceError(message) {
  airspaceState.error = message
}

export function setAirspaceLocation(location) {
  airspaceState.location = {
    ...location,
    center: location.center.map((value) => Number(value))
  }
  airspaceState.weather = buildMockWeather(airspaceState.location)
  airspaceState.error = ''

  if (location.keyword) {
    airspaceState.keyword = location.keyword
  }
}

export function clearAirspaceLocation() {
  airspaceState.location = null
  airspaceState.weather = null
}

export function createAirspaceSnapshot() {
  if (!airspaceState.location) {
    return null
  }

  const zoneSummary = relatedNoFlyZones.value.length
    ? relatedNoFlyZones.value
        .map((zone) => `${zone.name}（${zone.distanceText}，${zone.reason}）`)
        .join('；')
    : '附近未发现已配置禁飞区'

  return {
    type: 'airspace',
    title: `${airspaceState.location.keyword} 空域态势`,
    prompt: [
      `请分析地点 ${airspaceState.location.keyword} 的低空飞行态势。`,
      `位置：${airspaceState.location.district || airspaceState.location.address || '未知区域'}`,
      `天气：${airspaceState.weather?.condition || '未知'}，气温 ${airspaceState.weather?.temperature || '--'}，风力 ${airspaceState.weather?.windLevel || '--'}。`,
      `禁飞结论：${airspaceAssessment.value.title}。${airspaceAssessment.value.description}`,
      `附近限制区域：${zoneSummary}。`,
      '请给出无人机调度建议、风险提醒和是否适合执行巡检任务。'
    ].join('\n')
  }
}
