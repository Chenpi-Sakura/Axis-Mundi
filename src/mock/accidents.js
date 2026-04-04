export const accidents = [
  {
    id: 1,
    location: '成都市双流区机场路与航港路交叉口',
    longitude: 104.0132,
    latitude: 30.5814,
    type: '车辆碰撞',
    severity: 'high',
    severityText: '紧急',
    basicInfo: '两辆车相撞，有人员受伤',
    details: '一辆轿车与一辆货车在交叉口相撞，轿车司机受伤，货车轻微受损。事故发生在晚高峰期间，交叉口拥堵严重。',
    time: '2026-03-10 14:30:00',
    vehicles: '川A12345（轿车）、川A67890（货车）'
  },
  {
    id: 2,
    location: '成都市双流区天府大道南段',
    longitude: 104.0781,
    latitude: 30.5483,
    type: '车辆抛锚',
    severity: 'medium',
    severityText: '中等',
    basicInfo: '一辆客车在主车道抛锚',
    details: '长途客车发动机故障，停留在主车道，后方车流持续堆积，需要快速进行机动疏导。',
    time: '2026-03-10 15:15:00',
    vehicles: '川A24680（客车）'
  },
  {
    id: 3,
    location: '成都市双流区国际机场高速',
    longitude: 104.0432,
    latitude: 30.6064,
    type: '交通拥堵',
    severity: 'low',
    severityText: '轻微',
    basicInfo: '机场高速出口处交通拥堵',
    details: '机场高速出口车流量异常上升，车辆排队约 1 公里，需要无人机持续巡航评估排队长度和疏导效果。',
    time: '2026-03-10 16:00:00',
    vehicles: '多个车辆'
  }
]
