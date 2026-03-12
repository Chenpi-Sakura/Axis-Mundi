<template>
  <div id="container">
    <div id="controls">
      <div class="controls-header">
        <img src="/imgs/无人机.png" alt="无人机图标">
        <h1>天枢地轴</h1>
      </div>
      <hr>
      <div class="control-buttons">
        <button 
          @click="navigateTo('/')"
          :class="{ active: currentRoute === '/' }"
        >
          <h3>空域查询</h3>
        </button>
        <button 
          @click="navigateTo('/flight-plan')"
          :class="{ active: currentRoute === '/flight-plan' }"
        >
          <h3>飞行规划</h3>
        </button>
        <button 
          @click="navigateTo('/accident-warning')"
          :class="{ active: currentRoute === '/accident-warning' }"
        >
          <h3>事故告警</h3>
        </button>
        <button 
          @click="navigateTo('/data-center')"
          :class="{ active: currentRoute === '/data-center' }"
        >
          <h3>数据中心</h3>
        </button>
      </div>
    </div>
    <div class="content">
      <slot></slot>
    </div>
  </div>
</template>

<script setup>
import { useRouter, useRoute } from 'vue-router'
import { computed } from 'vue'

const router = useRouter()
const route = useRoute()

// 计算当前路由路径
const currentRoute = computed(() => {
  return route.path
})

const navigateTo = (path) => {
  router.push(path)
}
</script>

<style scoped>
#container {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
}

#controls {
  width: 180px;
  background-color: #ffffff;
  padding: 20px;
  box-shadow: 2px 0 5px rgba(0, 0, 0, 0.1);
  z-index: 10;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.controls-header {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  margin-bottom: 20px;
}

.controls-header img {
  width: 60px;
  height: auto;
}

#controls h1 {
  color: #1a365d;
  font-size: 28px;
  margin-top: 20px;
  font-family: "鸿蒙黑体", "Microsoft YaHei", Arial, sans-serif;
  flex: 1;
}

#controls hr {
  height: 1px;
  width: 100%;
  border: none;
  background-color: #c0c0c0;
}

.control-buttons {
  width: 100%;
  margin-top: 20px;
}

.control-buttons button {
  display: block;
  width: 100%;
  padding: 8px;
  margin-bottom: 10px;
  background-color: #ffffff;
  color: #4B5563;
  border-style: none;
  border-radius: 20px;
  cursor: pointer;
  font-size: 15px;
  transition: background-color 0.3s, color 0.3s, transform 0.2s;
}

.control-buttons button:hover {
  background-color: #1E40AF;
  color: #ffffff;
  transform: translateY(-2px);
}

.control-buttons button.active {
  background-color: #1E40AF;
  color: #ffffff;
  font-weight: bold;
  transform: translateY(-2px);
}

.content {
  flex: 1;
  position: relative;
  overflow: hidden;
}

@media screen and (max-width: 768px) {
  #controls {
    width: 150px;
  }

  #controls h1 {
    font-size: 18px;
  }

  .control-buttons button {
    font-size: 12px;
    padding: 10px 6px;
  }

  .controls-header img {
    width: 30px;
  }
}
</style>
