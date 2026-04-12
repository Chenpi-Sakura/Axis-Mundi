<template>
  <div class="layout-shell">
    <aside :class="['sidebar', { collapsed: sidebarCollapsed }]">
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

      <button class="collapse-btn" @click="toggleSidebar">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
          <path d="M12 4L6 10L12 16" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>
    </aside>

    <button 
      v-if="sidebarCollapsed" 
      class="expand-btn" 
      @click="toggleSidebar"
    >
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
        <path d="M8 4L14 10L8 16" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    </button>

    <main class="content-area">
      <slot></slot>
    </main>

    <GlobalAiPanel />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import GlobalAiPanel from './ai/GlobalAiPanel.vue'
import { uavState, uavSummary } from '../stores/uavStore'

const router = useRouter()
const route = useRoute()

const sidebarCollapsed = ref(true)

function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value
}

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
  background: rgba(255, 255, 255, 0.94);
  border-right: 1px solid rgba(122, 148, 184, 0.22);
  box-shadow: 18px 0 40px rgba(31, 62, 103, 0.08);
  display: flex;
  flex-direction: column;
  gap: 22px;
  z-index: 5;
  position: relative;
  transition: transform 0.3s ease, width 0.3s ease;
}

.sidebar.collapsed {
  transform: translateX(-100%);
  width: 0;
  padding: 0;
  overflow: hidden;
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

.collapse-btn {
  position: absolute;
  right: -44px;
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
  transition: background 0.2s ease;
}

.collapse-btn:hover {
  background: #1a3a6b;
}

.expand-btn {
  position: fixed;
  left: 12px;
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
  transition: background 0.2s ease;
  z-index: 10;
  box-shadow: 0 4px 12px rgba(20, 50, 89, 0.3);
}

.expand-btn:hover {
  background: #1a3a6b;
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
