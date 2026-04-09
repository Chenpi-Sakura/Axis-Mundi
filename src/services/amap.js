const DEFAULT_AMAP_KEY = import.meta.env.VITE_AMAP_KEY || '01cf41db7375b502f53c5fbc26de4ff3'
const DEFAULT_PLUGINS = [
  'AMap.Scale',
  'AMap.ToolBar',
  'AMap.ControlBar',
  'AMap.Geocoder',
  'AMap.PlaceSearch',
  'AMap.MouseTool',
  'AMap.PolygonEditor',
  'AMap.Buildings'
]

let amapPromise = null

function getAmapScriptUrl(plugins) {
  const params = new URLSearchParams({
    v: '2.0',
    key: DEFAULT_AMAP_KEY,
    plugin: plugins.join(',')
  })

  return `https://webapi.amap.com/maps?${params.toString()}`
}

function loadPlugins(AMap, plugins) {
  if (!plugins.length) {
    return Promise.resolve(AMap)
  }

  return new Promise((resolve) => {
    AMap.plugin(plugins, () => resolve(AMap))
  })
}

export function loadAmap(plugins = DEFAULT_PLUGINS) {
  if (window.AMap) {
    return loadPlugins(window.AMap, plugins)
  }

  if (!DEFAULT_AMAP_KEY) {
    return Promise.reject(new Error('未配置高德地图 Key，请设置 VITE_AMAP_KEY。'))
  }

  if (!amapPromise) {
    window._AMapSecurityConfig = {
      securityJsCode: '845a83c570897b2cb59ca11fd2647b0c'
    }
    amapPromise = new Promise((resolve, reject) => {
      const existingScript = document.querySelector('script[data-amap-loader="true"]')

      if (existingScript) {
        existingScript.addEventListener('load', () => resolve(window.AMap), { once: true })
        existingScript.addEventListener('error', () => reject(new Error('高德地图脚本加载失败。')), { once: true })
        return
      }

      const script = document.createElement('script')
      script.src = getAmapScriptUrl(DEFAULT_PLUGINS)
      script.async = true
      script.defer = true
      script.dataset.amapLoader = 'true'
      script.onload = () => {
        if (window.AMap) {
          resolve(window.AMap)
          return
        }

        reject(new Error('高德地图加载完成，但 AMap 对象不可用。'))
      }
      script.onerror = () => reject(new Error('高德地图脚本加载失败。'))
      document.head.appendChild(script)
    })
  }

  return amapPromise.then((AMap) => loadPlugins(AMap, plugins))
}

export function createAmap(container, AMap, options = {}) {
  return new AMap.Map(container, {
    center: [104.0668, 30.5728],
    zoom: 14,
    pitch: 0,
    rotation: 0,
    mapStyle: 'amap://styles/normal',
    viewMode: '3D',
    resizeEnable: true,
    ...options
  })
}

export function addBuildingsLayer(map, AMap) {
  const buildings = new AMap.Buildings({
    zIndex: 10,
    opacity: 0.95,
    order: 1
  })
  map.add(buildings)
  return buildings
}

export function normalizeLngLat(point) {
  if (Array.isArray(point)) {
    return [Number(point[0]), Number(point[1])]
  }

  if (point && typeof point.getLng === 'function' && typeof point.getLat === 'function') {
    return [point.getLng(), point.getLat()]
  }

  if (point && typeof point === 'object' && 'lng' in point && 'lat' in point) {
    return [Number(point.lng), Number(point.lat)]
  }

  return [0, 0]
}

export function polygonPathToArray(path) {
  return path.map((point) => normalizeLngLat(point))
}
