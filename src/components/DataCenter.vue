<template>
  <div class="data-center-container">
    <h2>数据中心</h2>
    <div class="data-cards">
      <div class="data-card">
        <h3>近30日车流量</h3>
        <div class="chart-container">
          <div class="traffic-chart">
            <div 
              v-for="(data, index) in trafficData" 
              :key="index" 
              class="traffic-bar"
              :style="{ height: data.value + '%' }"
            >
              <span class="bar-label">{{ data.date }}</span>
            </div>
          </div>
        </div>
        <div class="data-summary">
          <p>平均日车流量: {{ averageTraffic }} 辆</p>
          <p>最高日车流量: {{ maxTraffic }} 辆</p>
        </div>
      </div>
      <div class="data-card">
        <h3>近30日事故数量</h3>
        <div class="chart-container">
          <div class="accident-chart">
            <div 
              v-for="(data, index) in accidentData" 
              :key="index" 
              class="accident-bar"
              :style="{ height: data.value + '%' }"
            >
              <span class="bar-label">{{ data.date }}</span>
            </div>
          </div>
        </div>
        <div class="data-summary">
          <p>总事故数量: {{ totalAccidents }} 起</p>
          <p>平均日事故: {{ averageAccidents }} 起</p>
        </div>
      </div>
    </div>
    <div class="data-details">
      <h3>事故类型分布</h3>
      <div class="accident-type-distribution">
        <div 
          v-for="type in accidentTypes" 
          :key="type.name" 
          class="type-item"
        >
          <div class="type-name">{{ type.name }}</div>
          <div class="type-bar-container">
            <div 
              class="type-bar" 
              :style="{ width: type.percentage + '%' }"
            ></div>
          </div>
          <div class="type-count">{{ type.count }} 起</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

// 模拟近30天车流量数据
const trafficData = ref([
  { date: '1/3', value: 65 },
  { date: '2/3', value: 59 },
  { date: '3/3', value: 80 },
  { date: '4/3', value: 81 },
  { date: '5/3', value: 56 },
  { date: '6/3', value: 55 },
  { date: '7/3', value: 40 },
  { date: '8/3', value: 60 },
  { date: '9/3', value: 70 },
  { date: '10/3', value: 75 },
  { date: '11/3', value: 65 },
  { date: '12/3', value: 59 },
  { date: '13/3', value: 80 },
  { date: '14/3', value: 81 },
  { date: '15/3', value: 56 },
  { date: '16/3', value: 55 },
  { date: '17/3', value: 40 },
  { date: '18/3', value: 60 },
  { date: '19/3', value: 70 },
  { date: '20/3', value: 75 },
  { date: '21/3', value: 65 },
  { date: '22/3', value: 59 },
  { date: '23/3', value: 80 },
  { date: '24/3', value: 81 },
  { date: '25/3', value: 56 },
  { date: '26/3', value: 55 },
  { date: '27/3', value: 40 },
  { date: '28/3', value: 60 },
  { date: '29/3', value: 70 },
  { date: '30/3', value: 75 }
])

// 模拟近30天事故数据
const accidentData = ref([
  { date: '1/3', value: 20 },
  { date: '2/3', value: 15 },
  { date: '3/3', value: 25 },
  { date: '4/3', value: 30 },
  { date: '5/3', value: 10 },
  { date: '6/3', value: 15 },
  { date: '7/3', value: 5 },
  { date: '8/3', value: 10 },
  { date: '9/3', value: 15 },
  { date: '10/3', value: 20 },
  { date: '11/3', value: 25 },
  { date: '12/3', value: 15 },
  { date: '13/3', value: 20 },
  { date: '14/3', value: 25 },
  { date: '15/3', value: 10 },
  { date: '16/3', value: 15 },
  { date: '17/3', value: 5 },
  { date: '18/3', value: 10 },
  { date: '19/3', value: 15 },
  { date: '20/3', value: 20 },
  { date: '21/3', value: 25 },
  { date: '22/3', value: 15 },
  { date: '23/3', value: 20 },
  { date: '24/3', value: 25 },
  { date: '25/3', value: 10 },
  { date: '26/3', value: 15 },
  { date: '27/3', value: 5 },
  { date: '28/3', value: 10 },
  { date: '29/3', value: 15 },
  { date: '30/3', value: 20 }
])

// 事故类型分布
const accidentTypes = ref([
  { name: '车辆碰撞', count: 45, percentage: 45 },
  { name: '车辆抛锚', count: 25, percentage: 25 },
  { name: '交通拥堵', count: 20, percentage: 20 },
  { name: '其他', count: 10, percentage: 10 }
])

// 计算平均车流量
const averageTraffic = computed(() => {
  const total = trafficData.value.reduce((sum, item) => sum + item.value, 0)
  return Math.round(total / trafficData.value.length)
})

// 计算最高车流量
const maxTraffic = computed(() => {
  return Math.max(...trafficData.value.map(item => item.value))
})

// 计算总事故数量
const totalAccidents = computed(() => {
  return accidentTypes.value.reduce((sum, type) => sum + type.count, 0)
})

// 计算平均日事故
const averageAccidents = computed(() => {
  const total = accidentData.value.reduce((sum, item) => sum + item.value, 0)
  return (total / accidentData.value.length).toFixed(1)
})
</script>

<style scoped>
.data-center-container {
  width: 100%;
  height: 100%;
  padding: 20px;
  background-color: #f0f4f8;
  overflow-y: auto;
}

h2 {
  color: #1a365d;
  margin-bottom: 20px;
}

.data-cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 30px;
}

.data-card {
  background-color: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 20px;
}

.data-card h3 {
  color: #1a365d;
  margin-bottom: 15px;
  font-size: 18px;
}

.chart-container {
  height: 300px;
  margin-bottom: 15px;
}

.traffic-chart {
  display: flex;
  align-items: flex-end;
  height: 100%;
  gap: 5px;
  padding-bottom: 20px;
  position: relative;
}

.accident-chart {
  display: flex;
  align-items: flex-end;
  height: 100%;
  gap: 5px;
  padding-bottom: 20px;
  position: relative;
}

.traffic-bar {
  flex: 1;
  background-color: #3b82f6;
  border-radius: 4px 4px 0 0;
  position: relative;
  transition: height 0.5s ease;
}

.accident-bar {
  flex: 1;
  background-color: #ef4444;
  border-radius: 4px 4px 0 0;
  position: relative;
  transition: height 0.5s ease;
}

.bar-label {
  position: absolute;
  bottom: -20px;
  left: 0;
  right: 0;
  text-align: center;
  font-size: 10px;
  color: #666;
  transform: rotate(-45deg);
  transform-origin: center;
}

.data-summary {
  display: flex;
  justify-content: space-between;
  padding-top: 10px;
  border-top: 1px solid #e5e7eb;
}

.data-summary p {
  font-size: 14px;
  color: #4b5563;
  margin: 0;
}

.data-details {
  background-color: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 20px;
}

.data-details h3 {
  color: #1a365d;
  margin-bottom: 15px;
  font-size: 18px;
}

.accident-type-distribution {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.type-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.type-name {
  width: 100px;
  font-size: 14px;
  color: #4b5563;
}

.type-bar-container {
  flex: 1;
  height: 20px;
  background-color: #f3f4f6;
  border-radius: 10px;
  overflow: hidden;
}

.type-bar {
  height: 100%;
  background-color: #3b82f6;
  border-radius: 10px;
  transition: width 0.5s ease;
}

.type-count {
  width: 60px;
  text-align: right;
  font-size: 14px;
  color: #4b5563;
  font-weight: bold;
}

@media screen and (max-width: 768px) {
  .data-cards {
    grid-template-columns: 1fr;
  }
  
  .chart-container {
    height: 200px;
  }
  
  .bar-label {
    font-size: 8px;
  }
}
</style>
