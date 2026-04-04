export const zoneLevelOptions = [
  { value: 'no-fly', label: '禁飞' },
  { value: 'restricted', label: '限飞' },
  { value: 'watch', label: '观察' }
]

export const zoneLevelTextMap = {
  'no-fly': '禁飞',
  restricted: '限飞',
  watch: '观察'
}

export const defaultNoFlyZones = [
  {
    id: 'zone-airport-core',
    name: '双流机场净空核心区',
    level: 'no-fly',
    reason: '机场净空保护',
    notes: '禁止低空飞行器进入，保障民航起降安全。',
    active: true,
    polygon: [
      [103.982, 30.557],
      [104.035, 30.553],
      [104.044, 30.593],
      [103.992, 30.603]
    ]
  },
  {
    id: 'zone-expo-corridor',
    name: '天府大道会展限飞带',
    level: 'restricted',
    reason: '大型活动保障',
    notes: '需要审批后方可执行任务飞行。',
    active: true,
    polygon: [
      [104.056, 30.536],
      [104.104, 30.542],
      [104.098, 30.586],
      [104.049, 30.58]
    ]
  },
  {
    id: 'zone-logistics-watch',
    name: '机场物流园观察区',
    level: 'watch',
    reason: '重型车辆密集',
    notes: '允许飞行，但建议降低高度并关注风场变化。',
    active: true,
    polygon: [
      [104.017, 30.505],
      [104.062, 30.507],
      [104.058, 30.537],
      [104.013, 30.534]
    ]
  }
]
