<template>
  <div class="zone-page">
    <div class="page-container">
    <div class="page-header">
      <div>
        <h2>禁飞管理</h2>
        <p>统一查看和编辑限制空域，支持表单修改、多边形坐标编辑以及地图拖点调整。</p>
      </div>
      <div class="header-actions">
        <button class="ghost-button" @click="router.push('/')">返回空域查询</button>
        <button class="primary-button" @click="startDrawingZone">地图绘制</button>
      </div>
    </div>

    <div class="summary-grid">
      <div class="summary-card">
        <span>总区域数</span>
        <strong>{{ noFlyZoneState.zones.length }}</strong>
      </div>
      <div class="summary-card">
        <span>禁飞</span>
        <strong>{{ zoneStats.noFly }}</strong>
      </div>
      <div class="summary-card">
        <span>限飞</span>
        <strong>{{ zoneStats.restricted }}</strong>
      </div>
      <div class="summary-card">
        <span>观察</span>
        <strong>{{ zoneStats.watch }}</strong>
      </div>
    </div>

    <div class="page-layout">
      <section class="editor-panel">
        <div class="panel-actions-row">
          <button class="ghost-button" @click="createZoneAtCenter">中心生成</button>
          <button class="ghost-button" @click="resetNoFlyZones">恢复默认</button>
        </div>

        <div class="zone-list">
          <button
            v-for="zone in noFlyZoneState.zones"
            :key="zone.id"
            :class="['zone-chip', { active: noFlyZoneState.selectedZoneId === zone.id }]"
            @click="selectNoFlyZone(zone.id)"
          >
            <span>{{ zone.name }}</span>
            <small>{{ zoneLevelTextMap[zone.level] }}</small>
          </button>
        </div>

        <div v-if="selectedNoFlyZone" class="zone-editor">
          <label>
            <span>区域名称</span>
            <input :value="selectedNoFlyZone.name" @input="updateSelectedZone('name', $event.target.value)">
          </label>

          <div class="inline-fields">
            <label>
              <span>等级</span>
              <select :value="selectedNoFlyZone.level" @change="updateSelectedZone('level', $event.target.value)">
                <option v-for="option in zoneLevelOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </option>
              </select>
            </label>
            <label>
              <span>是否生效</span>
              <select :value="selectedNoFlyZone.active ? 'true' : 'false'" @change="updateSelectedZone('active', $event.target.value === 'true')">
                <option value="true">生效</option>
                <option value="false">停用</option>
              </select>
            </label>
          </div>

          <label>
            <span>限制原因</span>
            <input :value="selectedNoFlyZone.reason" @input="updateSelectedZone('reason', $event.target.value)">
          </label>

          <label>
            <span>说明备注</span>
            <textarea :value="selectedNoFlyZone.notes" @input="updateSelectedZone('notes', $event.target.value)"></textarea>
          </label>

          <label>
            <span>多边形坐标</span>
            <textarea v-model="polygonText"></textarea>
          </label>

          <p v-if="mapError" class="error-text">{{ mapError }}</p>
          <p class="hint-text">一行一个点，格式为 `经度,纬度`。选中区域后可直接在地图上拖动顶点。</p>

          <div class="panel-actions-row">
            <button class="primary-button" @click="applyPolygonText">应用坐标</button>
            <button class="ghost-button" @click="resetPolygonText">重置文本</button>
            <button class="danger-button" @click="deleteSelectedZone">删除区域</button>
          </div>
        </div>
      </section>

      <section class="map-panel">
        <div class="map-header">
          <h3>空域边界预览</h3>
          <p>点击区域可选中，拖点编辑会实时同步到左侧表单。</p>
        </div>
        <div ref="mapContainer" class="map-container"></div>
      </section>
    </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { addBuildingsLayer, createAmap, loadAmap, polygonPathToArray } from '../services/amap'
import { zoneLevelOptions, zoneLevelTextMap } from '../mock/noFlyZones'
import {
  addNoFlyZone,
  createNoFlyZone,
  noFlyZoneState,
  removeNoFlyZone,
  resetNoFlyZones,
  selectedNoFlyZone,
  selectNoFlyZone,
  updateNoFlyZone
} from '../stores/noFlyZoneStore'
import { getPolygonCenter } from '../utils/geo'

const router = useRouter()
const mapContainer = ref(null)
const polygonText = ref('')
const mapError = ref('')

let AMapApi = null
let map = null
let mouseTool = null
let mouseToolHandler = null
let polygonEditor = null
let editingZoneId = null

const zonePolygons = new Map()

const zoneStats = computed(() => {
  return noFlyZoneState.zones.reduce(
    (summary, zone) => {
      if (zone.level === 'no-fly') {
        summary.noFly += 1
      } else if (zone.level === 'restricted') {
        summary.restricted += 1
      } else {
        summary.watch += 1
      }

      return summary
    },
    { noFly: 0, restricted: 0, watch: 0 }
  )
})

watch(
  selectedNoFlyZone,
  (zone) => {
    polygonText.value = zone ? formatPolygonText(zone.polygon) : ''

    if (zone && map) {
      const polygon = zonePolygons.get(zone.id)
      if (polygon) {
        map.setFitView([polygon])
      }
    }
  },
  { immediate: true, deep: true }
)

watch(
  () => noFlyZoneState.zones.map((zone) => `${zone.id}:${zone.level}:${zone.active}:${zone.polygon.flat().join(',')}`).join('|'),
  () => {
    syncZonePolygons()
  },
  { deep: true }
)

watch(
  () => noFlyZoneState.selectedZoneId,
  () => {
    syncZonePolygons()
  }
)

onMounted(async () => {
  await initMap()
})

onUnmounted(() => {
  destroyPolygonEditor()

  if (mouseTool && mouseToolHandler) {
    mouseTool.off('draw', mouseToolHandler)
  }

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

    syncZonePolygons()
  } catch (error) {
    mapError.value = error instanceof Error ? error.message : '地图初始化失败。'
  }
}

function getZoneStyle(zone, isSelected) {
  const colorMap = {
    'no-fly': '#143259',
    restricted: '#3071F2',
    watch: '#89C2D9'
  }
  const color = colorMap[zone.level] || '#3071F2'

  return {
    strokeColor: color,
    strokeWeight: isSelected ? 4 : 2,
    strokeOpacity: zone.active ? 0.95 : 0.36,
    fillColor: color,
    fillOpacity: zone.active ? (isSelected ? 0.22 : 0.12) : 0.04
  }
}

function syncZonePolygons() {
  if (!map || !AMapApi) {
    return
  }

  const currentIds = new Set(noFlyZoneState.zones.map((zone) => zone.id))

  zonePolygons.forEach((polygon, zoneId) => {
    if (!currentIds.has(zoneId)) {
      if (editingZoneId === zoneId) {
        destroyPolygonEditor()
      }

      map.remove(polygon)
      zonePolygons.delete(zoneId)
    }
  })

  noFlyZoneState.zones.forEach((zone) => {
    const existingPolygon = zonePolygons.get(zone.id)
    if (existingPolygon) {
      existingPolygon.setOptions(getZoneStyle(zone, noFlyZoneState.selectedZoneId === zone.id))
      existingPolygon.setPath(zone.polygon)
      return
    }

    const polygon = new AMapApi.Polygon({
      path: zone.polygon,
      ...getZoneStyle(zone, noFlyZoneState.selectedZoneId === zone.id)
    })
    polygon.on('click', () => {
      selectNoFlyZone(zone.id)
    })
    map.add(polygon)
    zonePolygons.set(zone.id, polygon)
  })

  syncPolygonEditor()
}

function destroyPolygonEditor() {
  if (!polygonEditor) {
    return
  }

  polygonEditor.off('addnode', handlePolygonPathChange)
  polygonEditor.off('adjust', handlePolygonPathChange)
  polygonEditor.off('removenode', handlePolygonPathChange)
  polygonEditor.off('end', handlePolygonPathChange)
  polygonEditor.close()
  polygonEditor = null
  editingZoneId = null
}

function syncPolygonEditor() {
  if (!map || !AMapApi) {
    return
  }

  const zone = selectedNoFlyZone.value
  if (!zone || !zonePolygons.has(zone.id)) {
    destroyPolygonEditor()
    return
  }

  if (editingZoneId === zone.id && polygonEditor) {
    return
  }

  destroyPolygonEditor()
  polygonEditor = new AMapApi.PolygonEditor(map, zonePolygons.get(zone.id))
  polygonEditor.on('addnode', handlePolygonPathChange)
  polygonEditor.on('adjust', handlePolygonPathChange)
  polygonEditor.on('removenode', handlePolygonPathChange)
  polygonEditor.on('end', handlePolygonPathChange)
  polygonEditor.open()
  editingZoneId = zone.id
}

function handlePolygonPathChange() {
  const zone = selectedNoFlyZone.value
  if (!zone) {
    return
  }

  const polygon = zonePolygons.get(zone.id)
  if (!polygon) {
    return
  }

  const path = polygonPathToArray(polygon.getPath())
  updateNoFlyZone(zone.id, { polygon: path })
  polygonText.value = formatPolygonText(path)
}

function formatPolygonText(path) {
  return path.map(([lng, lat]) => `${lng.toFixed(6)},${lat.toFixed(6)}`).join('\n')
}

function parsePolygonText(value) {
  const points = value
    .split(/\n|;/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [lng, lat] = line.split(',').map((item) => Number(item.trim()))
      return [lng, lat]
    })

  if (points.length < 3 || points.some(([lng, lat]) => !Number.isFinite(lng) || !Number.isFinite(lat))) {
    throw new Error('至少需要 3 个有效坐标点，格式为“经度,纬度”。')
  }

  return points
}

function updateSelectedZone(field, value) {
  if (!selectedNoFlyZone.value) {
    return
  }

  updateNoFlyZone(selectedNoFlyZone.value.id, {
    [field]: value
  })
}

function applyPolygonText() {
  if (!selectedNoFlyZone.value) {
    return
  }

  try {
    updateNoFlyZone(selectedNoFlyZone.value.id, {
      polygon: parsePolygonText(polygonText.value)
    })
    mapError.value = ''
  } catch (error) {
    mapError.value = error instanceof Error ? error.message : '坐标格式不正确。'
  }
}

function resetPolygonText() {
  if (selectedNoFlyZone.value) {
    polygonText.value = formatPolygonText(selectedNoFlyZone.value.polygon)
  }
}

function createZoneAtCenter() {
  if (!map) {
    return
  }

  const center = polygonPathToArray([map.getCenter()])[0]
  const zone = createNoFlyZone(center)
  addNoFlyZone(zone)
  syncZonePolygons()
  map.setFitView([...zonePolygons.values()])
}

function startDrawingZone() {
  if (!map || !AMapApi) {
    mapError.value = '地图尚未初始化完成，暂时无法绘制。'
    return
  }

  if (!mouseTool) {
    mouseTool = new AMapApi.MouseTool(map)
  }

  if (mouseToolHandler) {
    mouseTool.off('draw', mouseToolHandler)
  }

  mouseToolHandler = (event) => {
    const polygon = event.obj
    const path = polygonPathToArray(polygon.getPath())
    map.remove(polygon)
    mouseTool.close()

    const zone = createNoFlyZone(getPolygonCenter(path))
    zone.polygon = path
    addNoFlyZone(zone)
    syncZonePolygons()
    polygonText.value = formatPolygonText(path)
    mouseTool.off('draw', mouseToolHandler)
  }

  mouseTool.on('draw', mouseToolHandler)
  mouseTool.polygon({
    strokeColor: '#3071F2',
    strokeWeight: 2,
    fillColor: '#89C2D9',
    fillOpacity: 0.16
  })
}

function deleteSelectedZone() {
  if (!selectedNoFlyZone.value) {
    return
  }

  removeNoFlyZone(selectedNoFlyZone.value.id)
}
</script>

<style scoped>
.page-container {
  width: 70%;
  margin: 0 auto;
}

.zone-page {
  height: 100%;
  padding: 24px;
  overflow-y: auto;
}

.page-header,
.header-actions,
.panel-actions-row,
.inline-fields {
  display: flex;
  gap: 12px;
}

.page-header {
  justify-content: space-between;
  margin-bottom: 18px;
}

.page-header h2,
.map-header h3 {
  color: var(--text-main);
}

.page-header p,
.map-header p,
.hint-text,
.error-text {
  margin-top: 8px;
  color: var(--text-subtle);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 18px;
}

.summary-card,
.editor-panel,
.map-panel {
  border-radius: 24px;
  border: 1px solid var(--panel-border);
  background: var(--panel-bg);
  box-shadow: var(--panel-shadow);
}

.summary-card {
  padding: 18px;
}

.summary-card span {
  font-size: 13px;
  color: var(--text-subtle);
}

.summary-card strong {
  display: block;
  margin-top: 12px;
  font-size: 28px;
  color: var(--text-main);
}

.page-layout {
  display: grid;
  grid-template-columns: 420px minmax(0, 1fr);
  gap: 16px;
  min-height: calc(100% - 196px);
}

.editor-panel {
  padding: 18px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-actions-row {
  flex-wrap: wrap;
}

.zone-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 16px 0;
}

.zone-chip {
  width: 100%;
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(248, 251, 255, 0.96);
  text-align: left;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.zone-chip.active {
  border: 1px solid rgba(48, 113, 242, 0.26);
  box-shadow: 0 12px 18px rgba(20, 50, 89, 0.08);
}

.zone-chip span {
  color: var(--text-main);
}

.zone-chip small {
  color: var(--text-subtle);
}

.zone-editor {
  display: flex;
  flex-direction: column;
  gap: 14px;
  overflow-y: auto;
  padding-right: 4px;
}

.zone-editor label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  color: var(--text-main);
  font-size: 13px;
}

.inline-fields label {
  flex: 1;
}

.zone-editor input,
.zone-editor select,
.zone-editor textarea {
  width: 100%;
  padding: 11px 12px;
  border: 1px solid var(--panel-border);
  border-radius: 14px;
  background: #f8fbff;
  color: var(--text-main);
}

.zone-editor textarea {
  min-height: 88px;
  resize: vertical;
}

.map-panel {
  padding: 18px;
  display: flex;
  flex-direction: column;
}

.map-container {
  flex: 1;
  min-height: 560px;
  margin-top: 14px;
  border-radius: 20px;
  overflow: hidden;
}

.primary-button,
.ghost-button,
.danger-button {
  padding: 11px 14px;
  border-radius: 14px;
}

.primary-button {
  background: var(--accent-gradient);
  color: #ffffff;
}

.ghost-button {
  background: rgba(137, 194, 217, 0.18);
  color: var(--text-main);
}

.danger-button {
  background: rgba(20, 50, 89, 0.12);
  color: var(--text-main);
}

.error-text {
  color: var(--navy);
}

@media screen and (max-width: 1200px) {
  .page-layout {
    grid-template-columns: 1fr;
  }

  .map-container {
    min-height: 420px;
  }
}

@media screen and (max-width: 820px) {
  .zone-page {
    padding: 18px;
  }

  .page-header,
  .header-actions,
  .summary-grid,
  .inline-fields {
    grid-template-columns: 1fr;
    flex-direction: column;
  }

  .summary-grid {
    display: grid;
  }
}
</style>
