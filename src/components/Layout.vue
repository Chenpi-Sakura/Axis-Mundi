<template>
  <div class="layout-shell">
    <aside class="sidebar">
      <div class="brand">
        <img src="/imgs/无人机.png" alt="无人机图标">
        <div>
          <h1>天枢地轴</h1>
          <p>低空无人机交通协同平台</p>
        </div>
      </div>

      <nav class="navigation">
        <button
          v-for="item in navigationItems"
          :key="item.path"
          :class="['nav-button', { active: currentRoute === item.path }]"
          @click="navigateTo(item.path)"
        >
          <span class="nav-label">{{ item.label }}</span>
          <span class="nav-description">{{ item.description }}</span>
        </button>
      </nav>

      <div class="sidebar-card">
        <div class="card-header">
          <span>机群态势</span>
          <strong>{{ uavSummary.total }}</strong>
        </div>
        <div class="stat-grid">
          <div>
            <span>执行中</span>
            <strong>{{ uavSummary.missionCounts.mission }}</strong>
          </div>
          <div>
            <span>返航中</span>
            <strong>{{ uavSummary.missionCounts.returning }}</strong>
          </div>
          <div>
            <span>低电量</span>
            <strong>{{ uavSummary.lowBatteryCount }}</strong>
          </div>
          <div>
            <span>平均电量</span>
            <strong>{{ uavSummary.averageBattery }}%</strong>
          </div>
        </div>
        <p class="sidebar-note">{{ lastUpdatedText }}</p>
      </div>
    </aside>

    <main class="content-area">
      <slot></slot>
    </main>

    <GlobalAiPanel />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import GlobalAiPanel from './ai/GlobalAiPanel.vue'
import { uavState, uavSummary } from '../stores/uavStore'

const router = useRouter()
const route = useRoute()

const navigationItems = [
  {
    path: '/',
    label: '空域查询',
    description: '地点搜索、天气和禁飞编辑'
  },
  {
    path: '/flight-plan',
    label: '飞行规划',
    description: '查看实时无人机与任务状态'
  },
  {
    path: '/accident-warning',
    label: '事故告警',
    description: '查看事件并发给全局 AI'
  },
  {
    path: '/data-center',
    label: '数据中心',
    description: '平台概览与历史统计看板'
  },
  {
    path: '/no-fly-zones',
    label: '禁飞管理',
    description: '统一查看与编辑限制空域'
  }
]

const currentRoute = computed(() => route.path)

const lastUpdatedText = computed(() => {
  if (!uavState.lastUpdated) {
    return '等待无人机轮询数据...'
  }

  const time = new Date(uavState.lastUpdated)
  const text = Number.isNaN(time.getTime())
    ? uavState.lastUpdated
    : time.toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })

  return `最近更新：${text}${uavState.error ? ` | ${uavState.error}` : ''}`
})

function navigateTo(path) {
  if (route.path !== path) {
    router.push(path)
  }
}
</script>

<style scoped>
.layout-shell {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  width: 288px;
  padding: 22px 18px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(243, 248, 252, 0.92));
  border-right: 1px solid rgba(122, 148, 184, 0.22);
  box-shadow: 18px 0 40px rgba(31, 62, 103, 0.08);
  display: flex;
  flex-direction: column;
  gap: 22px;
  z-index: 5;
}

.brand {
  display: flex;
  align-items: center;
  gap: 14px;
}

.brand img {
  width: 62px;
  height: 62px;
  object-fit: contain;
  padding: 10px;
  border-radius: 18px;
  background: linear-gradient(135deg, rgba(48, 113, 242, 0.12), rgba(202, 242, 201, 0.42));
}

.brand h1 {
  font-size: 28px;
  line-height: 1;
  color: var(--text-main);
}

.brand p {
  margin-top: 8px;
  color: var(--text-subtle);
  font-size: 13px;
}

.navigation {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.nav-button {
  width: 100%;
  padding: 14px 16px;
  border-radius: 18px;
  text-align: left;
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid transparent;
  transition: transform 160ms ease, box-shadow 160ms ease, border-color 160ms ease;
}

.nav-button:hover,
.nav-button.active {
  transform: translateY(-1px);
  border-color: rgba(65, 142, 242, 0.28);
  box-shadow: 0 12px 26px rgba(20, 50, 89, 0.1);
}

.nav-button.active {
  background: linear-gradient(135deg, rgba(48, 113, 242, 0.14), rgba(202, 242, 201, 0.46));
}

.nav-label {
  display: block;
  font-size: 16px;
  color: var(--text-main);
}

.nav-description {
  display: block;
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-subtle);
}

.sidebar-card {
  margin-top: auto;
  padding: 16px;
  border-radius: 22px;
  background: linear-gradient(180deg, rgba(20, 50, 89, 0.97), rgba(48, 113, 242, 0.92));
  color: #f6fbff;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header span {
  color: rgba(246, 251, 255, 0.72);
}

.card-header strong {
  font-size: 28px;
}

.stat-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-top: 16px;
}

.stat-grid div {
  padding: 12px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.06);
}

.stat-grid span {
  display: block;
  font-size: 12px;
  color: rgba(246, 251, 255, 0.66);
}

.stat-grid strong {
  display: block;
  margin-top: 8px;
  font-size: 18px;
}

.sidebar-note {
  margin-top: 14px;
  font-size: 12px;
  line-height: 1.5;
  color: rgba(246, 251, 255, 0.72);
}

.content-area {
  flex: 1;
  position: relative;
  min-width: 0;
  overflow: hidden;
}

@media screen and (max-width: 960px) {
  .layout-shell {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    padding: 14px;
    gap: 14px;
  }

  .navigation {
    flex-direction: row;
    overflow-x: auto;
  }

  .nav-button {
    min-width: 210px;
  }

  .sidebar-card {
    margin-top: 0;
  }

  .content-area {
    min-height: 0;
  }
}
</style>
