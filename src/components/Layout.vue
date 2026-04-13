<template>
  <div class="layout-shell">
    <aside :class="['sidebar', { collapsed: layoutState.sidebarCollapsed }]">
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

      <button class="toggle-btn" @click="toggleSidebar">
        <svg 
          width="20" 
          height="20" 
          viewBox="0 0 20 20" 
          fill="none"
          :style="{ transform: layoutState.sidebarCollapsed ? 'rotate(0deg)' : 'rotate(180deg)' }"
        >
          <path d="M8 4L14 10L8 16" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>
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
import { layoutState, toggleSidebar } from '../stores/layoutStore'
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
    path: '/decision',
    label: '智能决策',
    description: '多智能体协作推演优选方案'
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
  position: absolute;
  left: 24px;
  top: 24px;
  bottom: 24px;
  width: 288px;
  padding: 22px 18px;
  background: rgba(255, 255, 255, 0.97);
  border-radius: 24px;
  box-shadow: 0 8px 32px rgba(31, 62, 103, 0.15), 0 2px 8px rgba(31, 62, 103, 0.08);
  display: flex;
  flex-direction: column;
  gap: 22px;
    z-index: 10;
  transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: visible;
}

.sidebar.collapsed {
  transform: translateX(calc(-100% - 24px));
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
  background: rgba(48, 113, 242, 0.12);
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
  background: rgba(48, 113, 242, 0.14);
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

.toggle-btn {
  position: absolute;
  left: 300px;
  top: 50%;
  transform: translateY(-50%);
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--navy);
  color: white;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s ease, left 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  z-index: 6;
  box-shadow: 0 4px 12px rgba(20, 50, 89, 0.25);
}

.toggle-btn:hover {
  background: #1a3a6b;
}

.toggle-btn svg {
  transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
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

  .sidebar.collapsed {
    transform: translateX(0);
    height: 0;
    width: 100%;
    padding: 0;
  }

  .collapse-btn {
    display: none;
  }

  .expand-btn {
    top: auto;
    bottom: 12px;
    left: 50%;
    transform: translateX(-50%);
  }

  .navigation {
    flex-direction: row;
    overflow-x: auto;
  }

  .nav-button {
    min-width: 210px;
  }

  .content-area {
    min-height: 0;
  }
}
</style>
