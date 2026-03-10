<template>
  <div class="airspace-query-container">
    <div class="search-bar">
      <input type="text" placeholder="搜索位置..." class="search-input">
      <button class="search-button">搜索</button>
    </div>
    <div id="map-container">
      <!-- 高德地图容器 -->
      <div ref="mapContainer" class="map-container"></div>
      <div class="data-source">数据来源：高德地图</div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue'

let map = null
const mapContainer = ref(null)
let mapId = null

onMounted(() => {
  // 生成唯一的地图容器ID
  mapId = 'amap-' + Date.now()
  mapContainer.value.id = mapId
  
  // 初始化高德地图
  initMap()
})

onUnmounted(() => {
  // 清理地图资源
  if (map) {
    map.destroy()
    map = null
  }
  
  // 重置地图容器
  if (mapContainer.value) {
    mapContainer.value.innerHTML = ''
    mapContainer.value.id = ''
  }
  
  mapId = null
})

const initMap = () => {
  // 确保只初始化一次地图
  if (map || !mapId) return
  
  // 初始化高德地图
  map = new AMap.Map(mapId, {
    center: [104.0668, 30.5728],
    zoom: 14,
    pitch: 0,
    rotation: 0,
    mapStyle: 'amap://styles/light',
    viewMode: '3D',
    resizeEnable: true
  })

  // 添加地图控件
  map.addControl(new AMap.Scale())
  map.addControl(new AMap.ToolBar({
    position: 'RB',
    liteStyle: false,
    showZoomInfo: true,
    zoomInTip: '放大',
    zoomOutTip: '缩小'
  }))
  map.addControl(new AMap.ControlBar({
    position: 'RB',
    showZoomBar: false,
    showControlButton: true,
    zoomOnClick: true
  }))

  // 限制地图范围
  const bounds = new AMap.Bounds(
    [103.98, 30.50],
    [104.15, 30.65]
  )
  map.setBounds(bounds, true)
}
</script>

<style scoped>
.airspace-query-container {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.search-bar {
  position: absolute;
  top: 20px;
  left: 30px; 
  width: 300px; 
  background-color: #ffffff;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15); 
  border-radius: 6px;
  padding: 7px;
  z-index: 100;
  display: flex;
  gap: 10px;
}

.search-input {
  flex: 1;
  padding: 10px 15px;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.3s;
}

.search-input:focus {
  border-color: #1E40AF;
}

.search-button {
  padding: 10px 20px;
  background-color: #1E40AF;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s, transform 0.2s;
}

.search-button:hover {
  background-color: #40a9ff;
  transform: translateY(-1px);
}

.search-button:active {
  transform: translateY(0);
}

#map-container {
  flex: 1;
  position: relative;
  overflow: hidden;
}

.map-container {
  width: 100%;
  height: 100%;
  position: absolute;
  top: 0;
  left: 0;
  z-index: 1;
}

.data-source {
  position: absolute;
  bottom: 10px;
  right: 10px;
  background-color: rgba(255, 255, 255, 0.8);
  padding: 5px 10px;
  border-radius: 4px;
  font-size: 12px;
  color: #666;
  z-index: 10;
}
</style>
