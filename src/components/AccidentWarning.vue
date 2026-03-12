<template>
  <div class="accident-warning-container">
    <h2>事故告警</h2>
    <div class="content-layout">
      <div class="accident-list">
        <div v-for="accident in accidents" :key="accident.id" class="accident-card">
          <div class="accident-header">
            <div class="accident-location">{{ accident.location }}</div>
            <div :class="['accident-severity', accident.severity]">{{ accident.severityText }}</div>
          </div>
          <div class="accident-info">
            <p><strong>事故类型：</strong>{{ accident.type }}</p>
            <p><strong>基本情况：</strong>{{ accident.basicInfo }}</p>
            <div v-if="expandedAccidentId === accident.id" class="accident-details">
              <p><strong>详细情况：</strong>{{ accident.details }}</p>
              <p><strong>发生时间：</strong>{{ accident.time }}</p>
              <p><strong>涉及车辆：</strong>{{ accident.vehicles }}</p>
            </div>
          </div>
          <div class="accident-actions">
            <button 
              class="details-button" 
              @click="toggleDetails(accident.id)"
            >
              {{ expandedAccidentId === accident.id ? '收起详情' : '查看详情' }}
            </button>
            <button class="ai-button" @click="addToAIDialog(accident)">
              添加到 AI 对话框
            </button>
          </div>
        </div>
      </div>
      <div class="ai-dialog-container">
        <h3>AI 助手</h3>
        <div class="dialog-area">
          <div class="dialog-messages">
            <div v-for="message in messages" :key="message.id" :class="['message', message.type]">
              <div class="message-header">
                <span class="message-sender">{{ message.sender }}</span>
                <span class="message-time">{{ message.time }}</span>
              </div>
              <div class="message-content">{{ message.content }}</div>
              <div v-if="message.aiProcess && message.aiProcess.length > 0" class="ai-process">
                <div class="process-step" v-for="(step, stepIndex) in message.aiProcess" :key="stepIndex">
                  <span class="step-number">{{ stepIndex + 1 }}</span>
                  <span class="step-content">{{ step }}</span>
                </div>
              </div>
              <div v-if="message.solution" class="ai-solution">
                <h4>解决方案</h4>
                <p>{{ message.solution }}</p>
                <button class="apply-button" @click="applySolution(message.solution)">应用</button>
              </div>
            </div>
          </div>
          <div class="dialog-input-area">
            <input 
              type="text" 
              v-model="inputMessage" 
              placeholder="输入消息..."
              class="message-input"
              @keyup.enter="sendMessage"
            >
            <button class="send-button" @click="sendMessage">发送</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const expandedAccidentId = ref(null)
const messages = ref([
  {
    id: 1,
    type: 'ai',
    sender: 'AI 辅助决策助手',
    content: '您好！我是事故应急响应系统的 AI 辅助决策助手，随时为您提供帮助。',
    time: new Date().toLocaleTimeString(),
    aiProcess: [],
    solution: ''
  }
])
const inputMessage = ref('')
let messageIdCounter = 2

// 模拟事故数据
const accidents = ref([
  {
    id: 1,
    location: '成都市双流区机场路与航港路交叉口',
    type: '车辆碰撞',
    severity: 'high',
    severityText: '紧急',
    basicInfo: '两辆车相撞，有人员受伤',
    details: '一辆轿车与一辆货车在交叉口相撞，轿车司机受伤，货车轻微受损。事故发生在红灯期间，轿车闯红灯导致碰撞。',
    time: '2026-03-10 14:30:00',
    vehicles: '川A12345（轿车）、川A67890（货车）'
  },
  {
    id: 2,
    location: '成都市双流区天府大道南段',
    type: '车辆抛锚',
    severity: 'medium',
    severityText: '中等',
    basicInfo: '一辆客车在主车道抛锚',
    details: '一辆长途客车因发动机故障在天府大道南段主车道抛锚，影响交通流畅通。车上有20名乘客，暂无人员伤亡。',
    time: '2026-03-10 15:15:00',
    vehicles: '川A24680（客车）'
  },
  {
    id: 3,
    location: '成都市双流区国际机场高速',
    type: '交通拥堵',
    severity: 'low',
    severityText: '轻微',
    basicInfo: '机场高速出口处交通拥堵',
    details: '机场高速出口处因车流量过大导致交通拥堵，车辆排队长度约1公里，预计需要30分钟缓解。',
    time: '2026-03-10 16:00:00',
    vehicles: '多个车辆'
  }
])

// 切换详情显示
const toggleDetails = (id) => {
  expandedAccidentId.value = expandedAccidentId.value === id ? null : id
}

// 添加到 AI 对话框
const addToAIDialog = (accident) => {
  // 添加用户消息
  messages.value.push({
    id: messageIdCounter++,
    type: 'ai',
    sender: '辅助决策助手',
    content: `事故信息：${accident.location}，${accident.type}，${accident.severityText}`,
    time: new Date().toLocaleTimeString(),
    aiProcess: [],
    solution: ''
  })
  
  // 模拟 AI 思考过程
  setTimeout(() => {
    const aiMessageId = messageIdCounter++
    const aiMessage = {
      id: aiMessageId,
      type: 'ai',
      sender: 'AI 辅助决策助手',
      content: '正在分析事故数据...',
      time: new Date().toLocaleTimeString(),
      aiProcess: [
        '分析事故类型和严重程度',
        '评估现场情况和所需资源',
        '生成应急响应方案',
        '确定最佳处理流程'
      ],
      solution: ''
    }
    messages.value.push(aiMessage)
    
    // 模拟 AI 生成解决方案 - 使用$forceUpdate 确保响应式更新
    setTimeout(() => {
      const solutionText = `针对${accident.location}的${accident.type}事故，建议采取以下措施：\n1. 派遣${accident.severity === 'high' ? '紧急救援' : accident.severity === 'medium' ? '快速响应' : '常规'}团队前往现场\n2. 协调附近${accident.severity === 'high' ? '3' : accident.severity === 'medium' ? '2' : '1'}架无人机进行现场监测\n3. ${accident.type === '车辆碰撞' ? '联系医疗急救' : accident.type === '车辆抛锚' ? '联系拖车服务' : '疏导交通'}\n4. 建立临时指挥中心，实时监控现场情况`
      
      // 找到并更新这条消息
      const messageIndex = messages.value.findIndex(msg => msg.id === aiMessageId)
      if (messageIndex !== -1) {
        messages.value[messageIndex] = {
          ...messages.value[messageIndex],
          content: '分析完成，已生成解决方案',
          solution: solutionText
        }
      }
    }, 2000)
  }, 1000)
}

// 发送消息
const sendMessage = () => {
  if (!inputMessage.value.trim()) return
  
  // 添加用户消息
  messages.value.push({
    id: messageIdCounter++,
    type: 'user',
    sender: '用户',
    content: inputMessage.value,
    time: new Date().toLocaleTimeString(),
    aiProcess: [],
    solution: ''
  })
  
  const userMessage = inputMessage.value
  inputMessage.value = ''
  
  // 模拟 AI 回复
  setTimeout(() => {
    messages.value.push({
      id: messageIdCounter++,
      type: 'ai',
      sender: 'AI 辅助决策助手',
      content: `我收到了您的消息：${userMessage}。请问有什么可以帮助您的？`,
      time: new Date().toLocaleTimeString(),
      aiProcess: [],
      solution: ''
    })
  }, 1000)
}

// 应用解决方案
const applySolution = (solution) => {
  // 模拟应用解决方案
  messages.value.push({
    id: messageIdCounter++,
    type: 'system',
    sender: '系统',
    content: '解决方案已应用，正在下达至现场无人机执行...',
    time: new Date().toLocaleTimeString(),
    aiProcess: [],
    solution: ''
  })
  
  setTimeout(() => {
    messages.value.push({
      id: messageIdCounter++,
      type: 'system',
      sender: '系统',
      content: '解决方案已成功下达至现场无人机，无人机正在执行任务。',
      time: new Date().toLocaleTimeString(),
      aiProcess: [],
      solution: ''
    })
  }, 2000)
}

</script>

<style scoped>
.accident-warning-container {
  width: 100%;
  height: 100%;
  padding: 20px;
  background-color: #f0f4f8;
  overflow: hidden;
}

h2 {
  color: #1a365d;
  margin-bottom: 20px;
}

.content-layout {
  display: flex;
  gap: 20px;
  height: calc(100% - 60px);
  overflow: hidden;
}

.accident-list {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 15px;
  overflow-y: auto;
}

.accident-card {
  background-color: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 15px;
  transition: transform 0.2s, box-shadow 0.2s;
}

.accident-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
}

.accident-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.accident-location {
  font-weight: bold;
  font-size: 16px;
  color: #1a365d;
}

.accident-severity {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: bold;
}

.accident-severity.high {
  background-color: #fee2e2;
  color: #dc2626;
}

.accident-severity.medium {
  background-color: #fef3c7;
  color: #d97706;
}

.accident-severity.low {
  background-color: #dcfce7;
  color: #15803d;
}

.accident-info {
  margin-bottom: 15px;
}

.accident-info p {
  margin: 5px 0;
  color: #4b5563;
}

.accident-details {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #e5e7eb;
}

.accident-actions {
  display: flex;
  gap: 10px;
}

.details-button {
  padding: 8px 16px;
  background-color: #f3f4f6;
  color: #374151;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.details-button:hover {
  background-color: #e5e7eb;
}

.ai-button {
  padding: 8px 16px;
  background-color: #3b82f6;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.ai-button:hover {
  background-color: #2563eb;
}

/* AI对话容器 */
.ai-dialog-container {
  width: 400px;
  background-color: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.ai-dialog-container h3 {
  color: #1a365d;
  padding: 15px 20px;
  border-bottom: 1px solid #e5e7eb;
  margin: 0;
  font-size: 16px;
}

.dialog-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.dialog-messages {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.message {
  max-width: 80%;
  padding: 10px 15px;
  border-radius: 8px;
  position: relative;
}

.message.user {
  align-self: flex-end;
  background-color: #e3f2fd;
  border-bottom-right-radius: 2px;
}

.message.ai {
  align-self: flex-start;
  background-color: #f3f4f6;
  border-bottom-left-radius: 2px;
}

.message.system {
  align-self: center;
  background-color: #e8f5e8;
  font-size: 12px;
  color: #666;
  max-width: 90%;
}

.message-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 5px;
  font-size: 12px;
  color: #666;
}

.message-sender {
  font-weight: bold;
}

.message-content {
  margin-bottom: 10px;
}

.ai-process {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #e5e7eb;
}

.process-step {
  display: flex;
  align-items: flex-start;
  margin-bottom: 5px;
  font-size: 14px;
}

.step-number {
  background-color: #3b82f6;
  color: white;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  margin-right: 8px;
  flex-shrink: 0;
}

.ai-solution {
  margin-top: 10px;
  padding: 10px;
  background-color: #f0f9ff;
  border-radius: 6px;
  border-left: 4px solid #3b82f6;
}

.ai-solution h4 {
  margin-bottom: 8px;
  color: #1e40af;
  font-size: 14px;
}

.ai-solution p {
  margin-bottom: 10px;
  white-space: pre-line;
  font-size: 14px;
}

.apply-button {
  padding: 6px 12px;
  background-color: #3b82f6;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.apply-button:hover {
  background-color: #2563eb;
}

.dialog-input-area {
  padding: 15px;
  border-top: 1px solid #e5e7eb;
  display: flex;
  gap: 10px;
}

.message-input {
  flex: 1;
  padding: 10px 15px;
  border: 1px solid #d1d5db;
  border-radius: 20px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.3s;
}

.message-input:focus {
  border-color: #3b82f6;
}

.send-button {
  padding: 0 20px;
  background-color: #3b82f6;
  color: white;
  border: none;
  border-radius: 20px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.send-button:hover {
  background-color: #2563eb;
}

@media screen and (max-width: 768px) {
  .content-layout {
    flex-direction: column;
  }
  
  .ai-dialog-container {
    width: 100%;
    height: 40%;
  }
}
</style>