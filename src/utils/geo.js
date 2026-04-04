const EARTH_RADIUS = 6371000

function toRadians(value) {
  return (value * Math.PI) / 180
}

export function calculateDistanceMeters([lng1, lat1], [lng2, lat2]) {
  const deltaLat = toRadians(lat2 - lat1)
  const deltaLng = toRadians(lng2 - lng1)
  const radLat1 = toRadians(lat1)
  const radLat2 = toRadians(lat2)

  const a =
    Math.sin(deltaLat / 2) * Math.sin(deltaLat / 2) +
    Math.cos(radLat1) * Math.cos(radLat2) * Math.sin(deltaLng / 2) * Math.sin(deltaLng / 2)

  return 2 * EARTH_RADIUS * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
}

export function getPolygonCenter(points) {
  if (!points.length) {
    return [104.0668, 30.5728]
  }

  const totals = points.reduce(
    (accumulator, [lng, lat]) => {
      accumulator.lng += Number(lng)
      accumulator.lat += Number(lat)
      return accumulator
    },
    { lng: 0, lat: 0 }
  )

  return [totals.lng / points.length, totals.lat / points.length]
}

export function isPointInPolygon(point, polygon) {
  if (!polygon.length) {
    return false
  }

  const [x, y] = point
  let isInside = false

  for (let current = 0, previous = polygon.length - 1; current < polygon.length; previous = current++) {
    const [xi, yi] = polygon[current]
    const [xj, yj] = polygon[previous]

    const intersects = ((yi > y) !== (yj > y)) &&
      x < ((xj - xi) * (y - yi)) / ((yj - yi) || Number.EPSILON) + xi

    if (intersects) {
      isInside = !isInside
    }
  }

  return isInside
}

export function formatDistance(distance) {
  if (distance < 1000) {
    return `${Math.round(distance)} 米`
  }

  return `${(distance / 1000).toFixed(1)} 公里`
}
