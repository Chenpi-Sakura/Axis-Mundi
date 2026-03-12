<template>
  <div class="flight-plan-container">
    <h2>飞行规划</h2>
    <div class="search-area">
      <input 
        type="text" 
        v-model="searchQuery" 
        placeholder="搜索无人机编号..."
        class="search-input"
      >
    </div>
    <div class="drone-list">
      <div 
        v-for="drone in filteredDrones" 
        :key="drone.id" 
        class="drone-card"
      >
        <div class="drone-header">
          <div class="drone-id">无人机 {{ drone.id }}</div>
          <div :class="['drone-status', drone.status]">{{ drone.statusText }}</div>
        </div>
        <div class="drone-info">
          <p><strong>位置：</strong>{{ drone.location }}</p>
          <p><strong>航线：</strong>{{ drone.route }}</p>
          <p><strong>播报文字：</strong>{{ drone.announcement }}</p>
          <p v-if="drone.accidentId"><strong>处理事故：</strong>事故 {{ drone.accidentId }}</p>
        </div>
        <div class="drone-actions">
          <button class="edit-button" @click="editDrone(drone)">编辑</button>
          <button 
            :class="['status-button', drone.enabled ? 'enabled' : 'disabled']" 
            @click="toggleEnable(drone)"
          >
            {{ drone.enabled ? '停用' : '启用' }}
          </button>
        </div>
      </div>
    </div>
    
    <!-- 编辑对话框 -->
    <div v-if="editingDrone" class="edit-dialog">
      <div class="dialog-content">
        <h3>编辑无人机</h3>
        <div class="form-group">
          <label>无人机编号：</label>
          <input type="text" v-model="editingDrone.id" disabled>
        </div>
        <div class="form-group">
          <label>位置：</label>
          <input type="text" v-model="editingDrone.location">
        </div>
        <div class="form-group">
          <label>航线：</label>
          <input type="text" v-model="editingDrone.route">
        </div>
        <div class="form-group">
          <label>状态：</label>
          <select v-model="editingDrone.status">
            <option value="patrolling">巡逻中</option>
            <option value="processing">事故处理中</option>
            <option value="resting">休息中</option>
          </select>
        </div>
        <div class="form-group">
          <label>播报文字：</label>
          <input type="text" v-model="editingDrone.announcement">
        </div>
        <div class="form-actions">
          <button class="save-button" @click="saveDrone">保存</button>
          <button class="cancel-button" @click="cancelEdit">取消</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const searchQuery = ref('')
const editingDrone = ref(null)

// 模拟无人机数据
const drones = ref([
  {
    id: 1,
    location: '成都市双流区机场路',
    route: '机场路 → 航港路 → 天府大道',
    status: 'patrolling',
    statusText: '巡逻中',
    announcement: '正在执行巡逻任务，请保持安全距离',
    enabled: true,
    accidentId: null
  },
  {
    id: 2,
    location: '成都市双流区天府大道南段',
    route: '天府大道 → 剑南大道 → 机场路',
    status: 'processing',
    statusText: '事故处理中',
    announcement: '正在处理事故，请注意避让',
    enabled: true,
    accidentId: 1
  },
  {
    id: 3,
    location: '成都市双流区国际机场',
    route: '机场周边巡逻',
    status: 'resting',
    statusText: '休息中',
    announcement: '待机中，随时准备执行任务',
    enabled: true,
    accidentId: null
  },
  {
    id: 4,
    location: '成都市双流区航港路',
    route: '航港路 → 机场路 → 天府大道',
    status: 'processing',
    statusText: '事故处理中',
    announcement: '正在处理事故，请注意避让',
    enabled: true,
    accidentId: 2
  },
  {
    id: 5,
    location: '成都市双流区剑南大道',
    route: '剑南大道 → 天府大道 → 机场路',
    status: 'patrolling',
    statusText: '巡逻中',
    announcement: '正在执行巡逻任务，请保持安全距离',
    enabled: false,
    accidentId: null
  }
])

// 过滤无人机列表
const filteredDrones = computed(() => {
  if (!searchQuery.value) {
    return drones.value
  }
  return drones.value.filter(drone => 
    drone.id.toString().includes(searchQuery.value)
  )
})

// 编辑无人机
const editDrone = (drone) => {
  editingDrone.value = { ...drone }
}

// 保存无人机编辑
const saveDrone = () => {
  if (editingDrone.value) {
    const index = drones.value.findIndex(d => d.id === editingDrone.value.id)
    if (index !== -1) {
      drones.value[index] = { ...editingDrone.value }
    }
    editingDrone.value = null
  }
}

// 取消编辑
const cancelEdit = () => {
  editingDrone.value = null
}

// 切换启用/停用
const toggleEnable = (drone) => {
  drone.enabled = !drone.enabled
}
</script>

<style scoped>
.flight-plan-container {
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

.search-area {
  margin-bottom: 20px;
}

.search-input {
  width: 100%;
  padding: 10px 15px;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.3s;
}

.search-input:focus {
  border-color: #3b82f6;
}

.drone-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.drone-card {
  background-color: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 15px;
  transition: transform 0.2s, box-shadow 0.2s;
}

.drone-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
}

.drone-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.drone-id {
  font-weight: bold;
  font-size: 16px;
  color: #1a365d;
}

.drone-status {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: bold;
}

.drone-status.patrolling {
  background-color: #dcfce7;
  color: #15803d;
}

.drone-status.processing {
  background-color: #fee2e2;
  color: #dc2626;
}

.drone-status.resting {
  background-color: #fef3c7;
  color: #d97706;
}

.drone-info {
  margin-bottom: 15px;
}

.drone-info p {
  margin: 5px 0;
  color: #4b5563;
}

.drone-actions {
  display: flex;
  gap: 10px;
}

.edit-button {
  padding: 8px 16px;
  background-color: #3b82f6;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.edit-button:hover {
  background-color: #2563eb;
}

.status-button {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.status-button.enabled {
  background-color: #ef4444;
  color: white;
}

.status-button.enabled:hover {
  background-color: #dc2626;
}

.status-button.disabled {
  background-color: #10b981;
  color: white;
}

.status-button.disabled:hover {
  background-color: #059669;
}

/* 编辑对话框 */
.edit-dialog {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.dialog-content {
  background-color: #ffffff;
  border-radius: 8px;
  padding: 20px;
  width: 400px;
  max-width: 90%;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.dialog-content h3 {
  margin-bottom: 20px;
  color: #1a365d;
}

.form-group {
  margin-bottom: 15px;
}

.form-group label {
  display: block;
  margin-bottom: 5px;
  font-weight: bold;
  color: #4b5563;
}

.form-group input,
.form-group select {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.3s;
}

.form-group input:focus,
.form-group select:focus {
  border-color: #3b82f6;
}

.form-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 20px;
}

.save-button {
  padding: 8px 16px;
  background-color: #3b82f6;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.save-button:hover {
  background-color: #2563eb;
}

.cancel-button {
  padding: 8px 16px;
  background-color: #f3f4f6;
  color: #374151;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.cancel-button:hover {
  background-color: #e5e7eb;
}
</style>
