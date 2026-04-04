function buildSeed(source) {
  return Array.from(source).reduce((seed, character) => seed + character.charCodeAt(0), 0)
}

export function buildMockWeather(location) {
  const label = [location.keyword, location.district, location.adcode].filter(Boolean).join('-')
  const seed = buildSeed(label || 'sky-weather')
  const conditions = ['晴', '多云', '轻雾', '阵雨', '阴']
  const condition = conditions[seed % conditions.length]
  const temperature = 18 + (seed % 13)
  const windLevel = 1 + (seed % 6)
  const visibility = (4 + (seed % 7) * 0.8).toFixed(1)
  const humidity = 42 + (seed % 38)
  const flyable = !['阵雨'].includes(condition) && windLevel <= 4

  return {
    condition,
    temperature: `${temperature}°C`,
    windLevel: `${windLevel} 级`,
    visibility: `${visibility} km`,
    humidity: `${humidity}%`,
    flyable,
    advice: flyable ? '适合执行常规巡检与应急侦察任务。' : '建议降低飞行密度，仅保留必要巡检任务。',
    updatedAt: new Date().toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit'
    })
  }
}
