<template>
  <div class="airspace-page">
    <div class="map-shell">
      <div ref="mapContainer" class="map-container"></div>

      <section class="floating-card search-panel" :style="{ left: searchPanelLeft }">
        <form class="search-form" @submit.prevent="handleSearch">
          <div class="search-input-wrapper">
            <input
              :value="airspaceState.keyword"
              class="search-input"
              type="text"
              placeholder="搜索地点、道路、地标或事故位置"
              @input="handleInput($event.target.value)"
              @keydown.down.prevent="navigateSuggestion(1)"
              @keydown.up.prevent="navigateSuggestion(-1)"
              @keydown.enter.prevent="confirmSuggestion()"
              @keydown.esc="clearSuggestions"
              @blur="onInputBlur"
              @focus="onInputFocus"
            >
            <button v-if="airspaceState.keyword" class="clear-search-btn" type="button" @click="clearSearch">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
                <line x1="18" y1="6" x2="6" y2="18"/>
                <line x1="6" y1="6" x2="18" y2="18"/>
              </svg>
            </button>
          </div>
          <button class="primary-button" :disabled="airspaceState.loading">
            {{ airspaceState.loading ? '搜索中...' : '搜索' }}
          </button>
        </form>

        <div v-if="suggestions.length > 0" class="suggestions-dropdown">
          <button
            v-for="(s, idx) in suggestions"
            :key="s.id || s.name"
            :class="['suggestion-item', { active: activeSuggestionIdx === idx }]"
            type="button"
            @mousedown.prevent="selectSuggestion(s)"
          >
            <i class="ph ph-map-pin"></i>
            <div class="suggestion-text">
              <strong>{{ s.name }}</strong>
              <span>{{ s.address || s.district }}</span>
            </div>
          </button>
        </div>

        <p v-if="mapError" class="error-text">{{ mapError }}</p>
        <p v-else-if="airspaceState.error" class="error-text">{{ airspaceState.error }}</p>
        

        <div v-if="airspaceState.location" class="search-details">
          <div class="details-header">
            <div>
              <strong>{{ airspaceState.location.keyword }}</strong>
              <span>{{ airspaceState.location.address || airspaceState.location.district }}</span>
            </div>
            <button
              class="primary-button ghost-ai"
              type="button"
              @click="sendLocationToAi"
            >
              天枢分析
            </button>
          </div>

          <template v-if="showSearchDetails">
          <div v-if="airspaceState.weather" class="weather-grid">
            <div class="weather-row">
              <div class="weather-item">
                <svg class="weather-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <circle cx="12" cy="12" r="4"/>
                  <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>
                </svg>
                <span>天气</span>
                <strong>{{ airspaceState.weather.condition }}</strong>
              </div>
              <div class="weather-item">
                <svg class="weather-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>
                </svg>
                <span>气温</span>
                <strong>{{ airspaceState.weather.temperature }}</strong>
              </div>
            </div>
            <div class="weather-row">
              <div class="weather-item">
                <svg class="weather-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M9.59 4.59A2 2 0 1 1 11 8H2m10.59 11.41A2 2 0 1 0 14 16H2m15.73-8.27A2.5 2.5 0 1 1 19.5 12H2"/>
                </svg>
                <span>风力</span>
                <strong>{{ airspaceState.weather.windLevel }}</strong>
              </div>
              <div class="weather-item">
                <svg class="weather-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
                  <circle cx="12" cy="12" r="3"/>
                </svg>
                <span>能见度</span>
                <strong>{{ airspaceState.weather.visibility }}</strong>
              </div>
            </div>
          </div>

          <div class="weather-advice">
            <h4>飞行建议</h4>
            <p>{{ airspaceState.weather?.advice }}</p>
          </div>

          <div class="zone-summary">
            <div class="section-title">
              <h4>附近限制区域</h4>
              <small>{{ relatedNoFlyZones.length }} 个</small>
            </div>

            <div v-if="relatedNoFlyZones.length" class="zone-list">
              <div v-for="zone in relatedNoFlyZones.slice(0, 3)" :key="zone.id" class="zone-item">
                <strong>{{ zone.name }}</strong>
                <span>{{ zone.distanceText }} · {{ zone.reason }}</span>
              </div>
            </div>
            <p v-else class="empty-text">附近未发现已配置限制区域。</p>
          </div>
          </template>

          <button
            class="collapse-button full-width"
            type="button"
            @click="showSearchDetails = !showSearchDetails"
          >
            {{ showSearchDetails ? '收起地点状态' : '展开地点状态' }}
          </button>
        </div>
      </section>

      <section :class="['floating-card', 'uav-panel', { collapsed: isUavPanelCollapsed }]">
        <div class="panel-header">
          <div>
            <h3>实时无人机</h3>
            <p>{{ uavSummary.total }} 架在线</p>
          </div>
          <div class="panel-actions">
            <span class="live-chip">{{ latestUavText }}</span>
            <button class="collapse-button" type="button" @click="isUavPanelCollapsed = !isUavPanelCollapsed">
              {{ isUavPanelCollapsed ? '展开' : '收起' }}
            </button>
          </div>
        </div>

        <div class="uav-body" :class="{ expanded: !isUavPanelCollapsed }">
          <div class="uav-list">
            <button
              v-for="uav in nearestUavs"
              :key="uav.uav_id"
              :class="['uav-item', { active: uavState.selectedUavId === uav.uav_id }]"
              @click="focusUav(uav)"
            >
              <div>
                <strong>{{ uav.uav_id }}</strong>
                <span>{{ missionStateTextMap[uav.current_mission_state] }}</span>
              </div>
              <small>{{ uav.distanceText }}</small>
            </button>
          </div>

          <div v-if="selectedUav" class="selected-uav-card">
            <strong>{{ selectedUav.uav_id }} · {{ selectedUav.uav_model }}</strong>
            <p>电量 {{ selectedUav.battery_percent }}% · 链路 {{ selectedUav.link_quality }}% · 高度 {{ selectedUav.alt_relative.toFixed(1) }} m</p>
            <div class="tag-row">
              <span v-for="tag in selectedUav.detected_tags" :key="tag">{{ tag }}</span>
            </div>
          </div>
        </div>
      </section>

      <div class="map-footer">数据来源：高德地图 | 天气：本地假数据 | 禁飞编辑请前往“禁飞管理”</div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { addBuildingsLayer, createAmap, loadAmap, normalizeLngLat } from '../services/amap'
import {
  airspaceAssessment,
  airspaceState,
  createAirspaceSnapshot,
  relatedNoFlyZones,
  setAirspaceError,
  setAirspaceKeyword,
  setAirspaceLoading,
  setAirspaceLocation
} from '../stores/airspaceStore'
import { sendAiContext } from '../stores/aiStore'
import { noFlyZoneState } from '../stores/noFlyZoneStore'
import { missionStateTextMap, selectedUav, selectUav, uavState, uavSummary } from '../stores/uavStore'
import { calculateDistanceMeters, formatDistance } from '../utils/geo'
import { layoutState } from '../stores/layoutStore'

const router = useRouter()
const mapContainer = ref(null)
const mapError = ref('')
const showSearchDetails = ref(Boolean(airspaceState.location))
const isUavPanelCollapsed = ref(false)
const suggestions = ref([])
const isLoadingSuggestions = ref(false)
let suggestDebounceTimer = null
const activeSuggestionIdx = ref(-1)
const isInputFocused = ref(false)

// 搜索面板的动态 left 值，根据侧边栏状态调整
const searchPanelLeft = computed(() => {
  // 侧边栏宽度 288px + 左边距 24px = 312px
  // 展开时增加一些间距 (24px)，所以是 336px
  return layoutState.sidebarCollapsed ? '24px' : '336px'
})

let AMapApi = null
let map = null
let geocoder = null
let placeSearch = null
let searchMarker = null
let searchCircle = null

const zonePolygons = new Map()
const uavMarkers = new Map()

const latestUavText = computed(() => {
  if (!uavState.lastUpdated) {
    return '等待数据'
  }

  const value = new Date(uavState.lastUpdated)
  return Number.isNaN(value.getTime())
    ? uavState.lastUpdated
    : value.toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
})

const nearestUavs = computed(() => {
  const anchor = airspaceState.location?.center
  const list = [...uavState.items]

  if (anchor) {
    list.sort((left, right) => {
      return calculateDistanceMeters(anchor, [left.longitude, left.latitude]) - calculateDistanceMeters(anchor, [right.longitude, right.latitude])
    })
  }

  return list.slice(0, 4).map((uav) => ({
    ...uav,
    distanceText: anchor
      ? formatDistance(calculateDistanceMeters(anchor, [uav.longitude, uav.latitude]))
      : `${uav.ground_speed.toFixed(1)} m/s`
  }))
})

watch(
  () => noFlyZoneState.zones.map((zone) => `${zone.id}:${zone.level}:${zone.active}:${zone.polygon.flat().join(',')}`).join('|'),
  () => {
    syncZonePolygons()
  },
  { deep: true }
)

watch(
  () => uavState.items.map((uav) => `${uav.uav_id}:${uav.longitude}:${uav.latitude}:${uav.battery_percent}:${uav.current_mission_state}`).join('|'),
  () => {
    syncUavMarkers()
  },
  { deep: true }
)

watch(
  () => uavState.selectedUavId,
  () => {
    syncUavMarkers()

    if (selectedUav.value && map) {
      map.panTo([selectedUav.value.longitude, selectedUav.value.latitude])
    }
  }
)

watch(
  () => airspaceState.location ? `${airspaceState.location.keyword}:${airspaceState.location.center.join(',')}` : 'none',
  () => {
    showSearchDetails.value = Boolean(airspaceState.location)
    syncSearchMarker()
  },
  { immediate: true }
)

onMounted(async () => {
  await initMap()
})

onUnmounted(() => {
  if (map) {
    map.destroy()
    map = null
  }
})

async function initMap() {
  try {
    AMapApi = await loadAmap()
    if (!mapContainer.value) {
      return
    }

    map = createAmap(mapContainer.value, AMapApi)
    map.addControl(new AMapApi.Scale())
    map.addControl(new AMapApi.ToolBar({ position: 'RB' }))
    map.addControl(new AMapApi.ControlBar({ position: 'RB', showZoomBar: false }))
    map.setBounds(new AMapApi.Bounds([103.95, 30.48], [104.18, 30.66]), true)
    addBuildingsLayer(map, AMapApi)

    geocoder = new AMapApi.Geocoder({ city: '全国' })
    placeSearch = new AMapApi.PlaceSearch({
      city: '全国',
      citylimit: false,
      pageSize: 8,
      extensions: 'all'
    })

    syncZonePolygons()
    syncSearchMarker()
    syncUavMarkers()
  } catch (error) {
    mapError.value = error instanceof Error ? error.message : '地图初始化失败。'
  }
}

function getZoneStyle(zone) {
  const colorMap = {
    'no-fly': '#143259',
    restricted: '#3071F2',
    watch: '#89C2D9'
  }
  const color = colorMap[zone.level] || '#3071F2'

  return {
    strokeColor: color,
    strokeWeight: 2,
    strokeOpacity: zone.active ? 0.92 : 0.34,
    fillColor: color,
    fillOpacity: zone.active ? 0.14 : 0.04
  }
}

function syncZonePolygons() {
  if (!map || !AMapApi) {
    return
  }

  const currentIds = new Set(noFlyZoneState.zones.map((zone) => zone.id))

  zonePolygons.forEach((polygon, zoneId) => {
    if (!currentIds.has(zoneId)) {
      map.remove(polygon)
      zonePolygons.delete(zoneId)
    }
  })

  noFlyZoneState.zones.forEach((zone) => {
    const existingPolygon = zonePolygons.get(zone.id)

    if (existingPolygon) {
      existingPolygon.setOptions(getZoneStyle(zone))
      existingPolygon.setPath(zone.polygon)
      return
    }

    const polygon = new AMapApi.Polygon({
      path: zone.polygon,
      ...getZoneStyle(zone)
    })
    map.add(polygon)
    zonePolygons.set(zone.id, polygon)
  })
}

function syncSearchMarker() {
  if (!map || !AMapApi) {
    return
  }

  const location = airspaceState.location
  if (!location) {
    if (searchMarker) {
      map.remove(searchMarker)
      searchMarker = null
    }

    if (searchCircle) {
      map.remove(searchCircle)
      searchCircle = null
    }
    return
  }

  const labelText = `<div class="search-marker-label">${location.keyword}</div>`

  if (!searchMarker) {
    searchMarker = new AMapApi.Marker({
      position: location.center,
      offset: new AMapApi.Pixel(-13, -34),
      title: location.keyword,
      label: {
        direction: 'top',
        content: labelText
      }
    })
    map.add(searchMarker)
  } else {
    searchMarker.setPosition(location.center)
    searchMarker.setTitle(location.keyword)
    searchMarker.setLabel({
      direction: 'top',
      content: labelText
    })
  }

  if (!searchCircle) {
    searchCircle = new AMapApi.Circle({
      center: location.center,
      radius: 900,
      strokeColor: '#3071F2',
      strokeOpacity: 0.5,
      fillColor: '#89C2D9',
      fillOpacity: 0.12
    })
    map.add(searchCircle)
  } else {
    searchCircle.setCenter(location.center)
  }
}

function getUavMarkerContent(uav) {
  const selectedClass = uavState.selectedUavId === uav.uav_id ? 'is-selected' : ''
  return `
    <div class="uav-marker ${selectedClass}">
      <span class="uav-marker__id">${uav.uav_id}</span>
      <span class="uav-marker__battery">${uav.battery_percent}%</span>
    </div>
  `
}

function syncUavMarkers() {
  if (!map || !AMapApi) {
    return
  }

  const currentIds = new Set(uavState.items.map((uav) => uav.uav_id))

  uavMarkers.forEach((marker, uavId) => {
    if (!currentIds.has(uavId)) {
      map.remove(marker)
      uavMarkers.delete(uavId)
    }
  })

  uavState.items.forEach((uav) => {
    const position = [uav.longitude, uav.latitude]
    const existingMarker = uavMarkers.get(uav.uav_id)

    if (existingMarker) {
      existingMarker.setPosition(position)
      existingMarker.setContent(getUavMarkerContent(uav))
      existingMarker.setTitle(`${uav.uav_id} ${missionStateTextMap[uav.current_mission_state]}`)
      return
    }

    const marker = new AMapApi.Marker({
      position,
      offset: new AMapApi.Pixel(-36, -20),
      title: `${uav.uav_id} ${missionStateTextMap[uav.current_mission_state]}`,
      content: getUavMarkerContent(uav)
    })
    marker.on('click', () => {
      selectUav(uav.uav_id)
    })
    map.add(marker)
    uavMarkers.set(uav.uav_id, marker)
  })
}

function focusUav(uav) {
  selectUav(uav.uav_id)
  if (map) {
    map.setZoomAndCenter(15, [uav.longitude, uav.latitude])
  }
}

function searchByPlace(keyword) {
  if (!placeSearch) {
    console.warn('[搜索] PlaceSearch 未初始化')
    return Promise.resolve(null)
  }

  return new Promise((resolve) => {
    console.log('[搜索] 开始 PlaceSearch 查询:', keyword)
    const timeoutId = setTimeout(() => {
      console.warn('[搜索] PlaceSearch 超时，强制结束')
      resolve(null)
    }, 5000)

    placeSearch.search(keyword, (status, result) => {
      clearTimeout(timeoutId)
      console.log('[搜索] PlaceSearch 响应:', status, result)
      if (status !== 'complete' || !result?.poiList?.pois?.length) {
        resolve(null)
        return
      }

      const poi = result.poiList.pois.find((item) => item.location) || result.poiList.pois[0]
      if (!poi?.location) {
        resolve(null)
        return
      }

      resolve({
        keyword: poi.name || keyword,
        address: [poi.pname, poi.cityname, poi.adname, poi.address].filter(Boolean).join(' '),
        district: [poi.pname, poi.cityname, poi.adname].filter(Boolean).join(' '),
        adcode: poi.adcode || '',
        center: normalizeLngLat(poi.location),
        source: 'place-search'
      })
    })
  })
}

function searchByGeocode(keyword) {
  if (!geocoder) {
    console.warn('[搜索] Geocoder 未初始化')
    return Promise.resolve(null)
  }

  return new Promise((resolve) => {
    console.log('[搜索] 开始 Geocoder 查询:', keyword)
    const timeoutId = setTimeout(() => {
      console.warn('[搜索] Geocoder 超时，强制结束')
      resolve(null)
    }, 5000)

    geocoder.getLocation(keyword, (status, result) => {
      clearTimeout(timeoutId)
      console.log('[搜索] Geocoder 响应:', status, result)
      if (status !== 'complete' || !result?.geocodes?.length) {
        resolve(null)
        return
      }

      const geocode = result.geocodes[0]
      resolve({
        keyword,
        address: geocode.formattedAddress,
        district: [geocode.province, geocode.city, geocode.district].filter(Boolean).join(' '),
        adcode: geocode.adcode || '',
        center: normalizeLngLat(geocode.location),
        source: 'geocode'
      })
    })
  })
}

function waitForTimeout(message, delay = 8000) {
  return new Promise((_, reject) => {
    window.setTimeout(() => reject(new Error(message)), delay)
  })
}

function handleInput(value) {
  setAirspaceKeyword(value)
  activeSuggestionIdx.value = -1

  if (suggestDebounceTimer) {
    clearTimeout(suggestDebounceTimer)
  }

  if (!value.trim()) {
    suggestions.value = []
    return
  }

  suggestDebounceTimer = setTimeout(() => {
    fetchSuggestions(value)
  }, 280)
}

function fetchSuggestions(keyword) {
  if (!placeSearch) {
    return
  }

  isLoadingSuggestions.value = true

  placeSearch.search(keyword, (status, result) => {
    isLoadingSuggestions.value = false

    if (status !== 'complete' || !result?.poiList?.pois?.length) {
      suggestions.value = []
      return
    }

    suggestions.value = result.poiList.pois.slice(0, 8).map((poi) => ({
      id: poi.id,
      name: poi.name,
      address: [poi.pname, poi.cityname, poi.adname, poi.address].filter(Boolean).join(' '),
      district: [poi.pname, poi.cityname, poi.adname].filter(Boolean).join(' '),
      center: normalizeLngLat(poi.location),
      source: 'place-search'
    }))
  })
}

function selectSuggestion(s) {
  setAirspaceKeyword(s.name)
  suggestions.value = []
  activeSuggestionIdx.value = -1

  setAirspaceLocation({
    keyword: s.name,
    address: s.address,
    district: s.district,
    center: s.center,
    source: s.source
  })

  if (map) {
    map.setZoomAndCenter(15, s.center)
  }
}

function navigateSuggestion(dir) {
  if (!suggestions.value.length) return

  const next = activeSuggestionIdx.value + dir
  if (next >= -1 && next < suggestions.value.length) {
    activeSuggestionIdx.value = next
  }
}

function confirmSuggestion() {
  if (activeSuggestionIdx.value >= 0 && suggestions.value[activeSuggestionIdx.value]) {
    selectSuggestion(suggestions.value[activeSuggestionIdx.value])
  } else {
    handleSearch()
  }
}

function clearSuggestions() {
  suggestions.value = []
  activeSuggestionIdx.value = -1
}

function clearSearch() {
  setAirspaceKeyword('')
  suggestions.value = []
  activeSuggestionIdx.value = -1
  showSearchDetails.value = false
  airspaceState.location = null
  airspaceState.weather = null
}

function onInputFocus() {
  isInputFocused.value = true
  if (suggestions.value.length > 0) {
    clearTimeout(suggestDebounceTimer)
    fetchSuggestions(airspaceState.keyword)
  }
}

function onInputBlur() {
  isInputFocused.value = false
  setTimeout(() => {
    suggestions.value = []
    activeSuggestionIdx.value = -1
  }, 200)
}

async function resolveSearchResult(keyword) {
  const placeMatch = await searchByPlace(keyword)
  if (placeMatch) {
    return placeMatch
  }

  return searchByGeocode(keyword)
}

async function handleSearch() {
  const keyword = airspaceState.keyword.trim()
  if (!keyword) {
    setAirspaceError('请输入要搜索的地点。')
    return
  }

  if (!placeSearch && !geocoder) {
    setAirspaceError('地图搜索能力尚未初始化完成，请稍后重试。')
    return
  }

  setAirspaceLoading(true)
  setAirspaceError('')

  try {
    console.log('[搜索] 开始搜索:', keyword, { placeSearch: !!placeSearch, geocoder: !!geocoder })
    const location = await Promise.race([
      resolveSearchResult(keyword),
      waitForTimeout('搜索超时，请稍后重试或换一个关键词。')
    ])
    console.log('[搜索] 完成，结果:', location)

    if (!location) {
      throw new Error('未找到该地点，请尝试更完整的名称，例如学校全称或具体地标。')
    }

    setAirspaceLocation(location)
    showSearchDetails.value = true

    if (map) {
      map.setZoomAndCenter(15, location.center)
    }
  } catch (error) {
    console.error('[搜索] 异常:', error)
    setAirspaceError(error instanceof Error ? error.message : '搜索失败，请稍后重试。')
  } finally {
    setAirspaceLoading(false)
  }
}

function sendLocationToAi() {
  const snapshot = createAirspaceSnapshot()
  if (snapshot) {
    sendAiContext(snapshot)
  }
}

function goToNoFlyZones() {
  router.push('/no-fly-zones')
}
</script>

<style scoped>
.airspace-page,
.map-shell {
  width: 100%;
  height: 100%;
}

.map-shell {
  position: relative;
  overflow: hidden;
}

.map-container {
  width: 100%;
  height: 100%;
}

.floating-card {
  position: absolute;
  border: 1px solid var(--panel-border);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: var(--panel-shadow);
  backdrop-filter: blur(14px);
  z-index: 8;
}

.search-panel {
  top: 20px;
  left: 24px;
  width: min(540px, calc(100% - 48px));
  padding: 14px;
  transition: left 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.search-form {
  display: flex;
  gap: 10px;
  position: relative;
}

.suggestions-dropdown {
  position: absolute;
  top: calc(100% - 4px);
  left: 14px;
  right: 14px;
  background: #fff;
  border: 1px solid var(--panel-border);
  border-radius: 16px;
  box-shadow: 0 8px 24px rgba(20, 50, 89, 0.14);
  z-index: 100;
  overflow: hidden;
  max-height: 320px;
  overflow-y: auto;
}

.suggestion-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border: none;
  background: transparent;
  text-align: left;
  cursor: pointer;
  border-bottom: 1px solid rgba(137, 194, 217, 0.2);
  transition: background 0.15s;
}

.suggestion-item:last-child {
  border-bottom: none;
}

.suggestion-item:hover,
.suggestion-item.active {
  background: rgba(48, 113, 242, 0.08);
}

.suggestion-item i {
  font-size: 16px;
  color: #3071F2;
  flex-shrink: 0;
}

.suggestion-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.suggestion-text strong {
  font-size: 14px;
  color: var(--text-main);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.suggestion-text span {
  font-size: 12px;
  color: var(--text-subtle);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.search-input-wrapper {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
}

.search-input {
  width: 100%;
  padding: 12px 38px 12px 14px;
  border: 1px solid var(--panel-border);
  border-radius: 16px;
  background: #f8fbff;
  color: var(--text-main);
  box-sizing: border-box;
}

.clear-search-btn {
  position: absolute;
  right: 8px;
  width: 24px;
  height: 24px;
  border: none;
  background: transparent;
  color: var(--text-subtle);
  cursor: pointer;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10;
}

.clear-search-btn svg {
  width: 14px;
  height: 14px;
  pointer-events: none;
}

.clear-search-btn:hover {
  background: rgba(0, 0, 0, 0.06);
  color: var(--text-main);
}

.collapse-button.full-width {
  width: 100%;
  margin-top: 12px;
}

.primary-button,
.ghost-button,
.collapse-button {
  padding: 11px 14px;
  border-radius: 14px;
  white-space: nowrap;
}

.primary-button {
  background: var(--accent-gradient);
  color: #ffffff;
}

.ghost-button,
.collapse-button {
  background: rgba(137, 194, 217, 0.18);
  color: var(--text-main);
}

.ghost-ai {
  margin-left: auto;
}

.hint-text,
.error-text,
.empty-text,
.weather-advice span,
.zone-item span,
.uav-item span,
.uav-item small,
.details-header span {
  font-size: 12px;
  color: var(--text-subtle);
}

.hint-text,
.error-text {
  margin-top: 10px;
}

.error-text {
  color: var(--navy);
}

.search-details {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid rgba(137, 194, 217, 0.36);
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.details-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.details-header strong {
  display: block;
  color: var(--text-main);
}

.status-chip,
.live-chip,
.tag-row span {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 11px;
  color: var(--navy);
  background: rgba(202, 242, 201, 0.72);
}

.selected-uav-card {
  padding: 12px;
  border-radius: 18px;
  background: rgba(248, 251, 255, 0.96);
}

.weather-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border-radius: 18px;
  background: rgba(248, 251, 255, 0.96);
}

.weather-row {
  display: flex;
  gap: 8px;
}

.weather-icon {
  width: 16px;
  height: 16px;
  color: #3071F2;
  flex-shrink: 0;
}

.weather-item {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.7);
  border-radius: 12px;
}

.weather-item span {
  font-size: 13px;
  color: var(--text-subtle);
}

.weather-item strong {
  font-size: 14px;
  color: var(--text-main);
  margin-left: auto;
}

.weather-advice h4 {
  font-size: 14px;
  font-weight: 600;
  color: var(--accent);
  margin: 0 0 8px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.weather-advice h4::before {
  content: '';
  display: inline-block;
  width: 4px;
  height: 14px;
  background: var(--accent);
  border-radius: 2px;
}

.weather-advice p {
  margin: 0;
  color: var(--text-main);
  font-size: 13px;
  line-height: 1.6;
}

.section-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.section-title h4,
.panel-header h3 {
  color: var(--text-main);
}

.zone-list,
.uav-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.zone-list {
  background: rgba(48, 113, 242, 0.06);
  border-radius: 14px;
  padding: 12px;
}

.zone-item strong,
.uav-item strong,
.selected-uav-card strong {
  display: block;
  color: var(--text-main);
}

.uav-panel {
  right: 24px;
  bottom: 90px;
  width: 380px;
  padding: 18px;
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.uav-panel.collapsed {
  width: 280px;
}

.panel-header,
.panel-actions,
.uav-item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.panel-actions {
  align-items: center;
}

.panel-header p {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-subtle);
}

.uav-body {
  margin-top: 20px;
  max-height: 0;
  overflow: hidden;
  transition: max-height 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.uav-body.expanded {
  max-height: 600px;
}

.uav-item {
  width: 100%;
  text-align: left;
  align-items: center;
  padding: 12px 16px;
  border-radius: 999px;
  border: 1px solid transparent;
  background: rgba(248, 251, 255, 0.96);
  transition: all 0.2s ease;
}

.uav-item div {
  flex: 1;
  min-width: 0;
}

.uav-item div strong,
.uav-item div span {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.uav-item:hover {
  background: rgba(137, 194, 217, 0.25);
}

.uav-item.active {
  background: rgba(48, 113, 242, 0.12);
  border: 1px solid rgba(48, 113, 242, 0.3);
}

.selected-uav-card {
  margin-top: 12px;
}

.selected-uav-card p {
  margin-top: 8px;
  font-size: 13px;
  color: var(--text-main);
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.map-footer {
  position: absolute;
  left: 50%;
  bottom: 16px;
  transform: translateX(-50%);
  padding: 8px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.9);
  font-size: 12px;
  color: var(--text-subtle);
  z-index: 8;
}

:deep(.uav-marker) {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(20, 50, 89, 0.92);
  color: #ffffff;
  box-shadow: 0 10px 24px rgba(20, 50, 89, 0.22);
}

:deep(.uav-marker.is-selected) {
  background: var(--accent-gradient);
}

:deep(.uav-marker__id) {
  font-size: 12px;
  font-weight: 700;
}

:deep(.uav-marker__battery) {
  font-size: 11px;
  opacity: 0.84;
}

:deep(.search-marker-label) {
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(48, 113, 242, 0.92);
  color: #ffffff;
  font-size: 12px;
  box-shadow: 0 10px 18px rgba(20, 50, 89, 0.16);
}

@media screen and (max-width: 1100px) {
}

@media screen and (max-width: 860px) {
  .search-panel,
  .uav-panel {
    width: calc(100% - 28px);
    left: 14px;
    right: 14px;
  }

  .search-panel {
    top: 14px;
  }

  .uav-panel {
    bottom: 14px;
  }

  .ghost-ai {
    margin-left: 0;
  }

  .map-footer {
    display: none;
  }
}

@media screen and (max-width: 720px) {
  .search-form,
  .details-header,
  .panel-header,
  .panel-actions {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
