import { computed, reactive } from 'vue'
import { defaultNoFlyZones } from '../mock/noFlyZones'

const STORAGE_KEY = 'sky-no-fly-zones'

function cloneZone(zone) {
  return {
    ...zone,
    polygon: zone.polygon.map(([lng, lat]) => [Number(lng), Number(lat)])
  }
}

function cloneDefaultZones() {
  return defaultNoFlyZones.map((zone) => cloneZone(zone))
}

function loadZones() {
  if (typeof window === 'undefined') {
    return cloneDefaultZones()
  }

  try {
    const stored = window.localStorage.getItem(STORAGE_KEY)

    if (!stored) {
      return cloneDefaultZones()
    }

    const parsed = JSON.parse(stored)
    if (!Array.isArray(parsed) || !parsed.length) {
      return cloneDefaultZones()
    }

    return parsed.map((zone) => cloneZone(zone))
  } catch {
    return cloneDefaultZones()
  }
}

function persistZones(zones) {
  if (typeof window === 'undefined') {
    return
  }

  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(zones))
}

const initialZones = loadZones()

export const noFlyZoneState = reactive({
  zones: initialZones,
  selectedZoneId: initialZones[0]?.id || null
})

export const selectedNoFlyZone = computed(() => {
  return noFlyZoneState.zones.find((zone) => zone.id === noFlyZoneState.selectedZoneId) || null
})

export function selectNoFlyZone(zoneId) {
  noFlyZoneState.selectedZoneId = zoneId
}

export function createNoFlyZone(center = [104.0668, 30.5728]) {
  const [lng, lat] = center
  return {
    id: `zone-${Date.now()}`,
    name: '新建禁飞区域',
    level: 'restricted',
    reason: '待补充',
    notes: '请补充该区域限制说明。',
    active: true,
    polygon: [
      [lng - 0.008, lat - 0.005],
      [lng + 0.008, lat - 0.005],
      [lng + 0.008, lat + 0.005],
      [lng - 0.008, lat + 0.005]
    ]
  }
}

export function addNoFlyZone(zone) {
  noFlyZoneState.zones = [...noFlyZoneState.zones, cloneZone(zone)]
  noFlyZoneState.selectedZoneId = zone.id
  persistZones(noFlyZoneState.zones)
}

export function updateNoFlyZone(zoneId, patch) {
  noFlyZoneState.zones = noFlyZoneState.zones.map((zone) => {
    if (zone.id !== zoneId) {
      return zone
    }

    return cloneZone({
      ...zone,
      ...patch
    })
  })

  persistZones(noFlyZoneState.zones)
}

export function removeNoFlyZone(zoneId) {
  noFlyZoneState.zones = noFlyZoneState.zones.filter((zone) => zone.id !== zoneId)
  noFlyZoneState.selectedZoneId = noFlyZoneState.zones[0]?.id || null
  persistZones(noFlyZoneState.zones)
}

export function resetNoFlyZones() {
  noFlyZoneState.zones = cloneDefaultZones()
  noFlyZoneState.selectedZoneId = noFlyZoneState.zones[0]?.id || null
  persistZones(noFlyZoneState.zones)
}
