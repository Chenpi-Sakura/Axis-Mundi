<template>
  <div class="ai-shell">
    <button class="launcher" @click="toggleAiPanel">
      {{ aiState.isOpen ? '收起 AI' : '全局 AI' }}
    </button>

    <aside v-if="aiState.isOpen" class="panel">
      <div class="panel-header">
        <div>
          <h3>全局 AI 助手</h3>
          <p>{{ modeNote }}</p>
        </div>
        <button class="icon-button" @click="closeAiPanel">×</button>
      </div>

      <div class="panel-controls">
        <label>
          <span>回复模式</span>
          <select :value="aiState.mode" @change="setAiMode($event.target.value)">
            <option value="mock">模拟模式</option>
            <option value="real">真实接口</option>
          </select>
        </label>
        <button class="ghost-button" @click="resetAiConversation">清空会话</button>
      </div>

      <div ref="messageContainer" class="message-container">
        <div
          v-for="message in aiState.messages"
          :key="message.id"
          :class="['message', message.role]"
        >
          <div class="message-meta">
            <span>{{ roleTextMap[message.role] }}</span>
            <span>{{ message.time }}</span>
          </div>
          <pre class="message-content">{{ message.content }}</pre>
          <div v-if="message.contextType" class="message-tag">
            上下文：{{ contextTextMap[message.contextType] || message.contextType }}
          </div>
        </div>
      </div>

      <div class="composer">
        <textarea
          v-model="draft"
          placeholder="问我空域、事故、飞行计划或实时无人机状态..."
          @keydown="handleKeydown"
        />
        <div class="composer-actions">
          <span v-if="aiState.error" class="error-text">{{ aiState.error }}</span>
          <button class="primary-button" :disabled="aiState.sending" @click="handleSend">
            {{ aiState.sending ? '发送中...' : '发送' }}
          </button>
        </div>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import {
  aiState,
  closeAiPanel,
  getAiModeNote,
  resetAiConversation,
  sendAiMessage,
  setAiMode,
  toggleAiPanel
} from '../../stores/aiStore'

const roleTextMap = {
  assistant: 'AI 助手',
  user: '你',
  system: '系统'
}

const contextTextMap = {
  airspace: '空域态势',
  accident: '事故告警',
  uav: '无人机',
  platform: '平台总览'
}

const draft = ref('')
const messageContainer = ref(null)
const modeNote = computed(() => getAiModeNote())

watch(
  () => aiState.messages.length,
  async () => {
    await nextTick()

    if (messageContainer.value) {
      messageContainer.value.scrollTop = messageContainer.value.scrollHeight
    }
  }
)

function handleSend() {
  const content = draft.value.trim()
  if (!content) {
    return
  }

  sendAiMessage(content)
  draft.value = ''
}

function handleKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    handleSend()
  }
}
</script>

<style scoped>
.ai-shell {
  position: fixed;
  right: 24px;
  top: 24px;
  z-index: 50;
}

.launcher {
  position: absolute;
  right: 0;
  top: 0;
  padding: 12px 18px;
  border-radius: 999px;
  background: var(--accent-gradient);
  color: #ffffff;
  box-shadow: 0 18px 30px rgba(20, 50, 89, 0.18);
}

.panel {
  width: 360px;
  height: min(720px, calc(100vh - 48px));
  margin-top: 54px;
  border: 1px solid rgba(109, 144, 201, 0.28);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.97);
  box-shadow: 0 22px 44px rgba(18, 53, 98, 0.18);
  backdrop-filter: blur(16px);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: slide-in 180ms ease-out;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  padding: 18px 18px 14px;
  border-bottom: 1px solid rgba(109, 144, 201, 0.18);
}

.panel-header h3 {
  font-size: 18px;
  color: var(--text-main);
}

.panel-header p {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-subtle);
}

.icon-button {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(16, 35, 63, 0.08);
  color: var(--text-main);
}

.panel-controls {
  display: flex;
  align-items: end;
  gap: 12px;
  padding: 14px 18px;
  border-bottom: 1px solid rgba(109, 144, 201, 0.12);
}

.panel-controls label {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  color: var(--text-subtle);
}

.panel-controls select {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid rgba(109, 144, 201, 0.24);
  border-radius: 12px;
  background: #f7faff;
  color: var(--text-main);
}

.ghost-button,
.primary-button {
  padding: 10px 14px;
  border-radius: 12px;
}

.ghost-button {
  background: rgba(16, 35, 63, 0.06);
  color: var(--text-main);
}

.primary-button {
  background: var(--accent-gradient);
  color: #ffffff;
}

.primary-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.message-container {
  flex: 1;
  padding: 18px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  background: linear-gradient(180deg, rgba(244, 248, 252, 0.4), rgba(244, 248, 252, 0));
}

.message {
  padding: 12px 14px;
  border-radius: 18px;
  max-width: 92%;
}

.message.assistant {
  align-self: flex-start;
  background: rgba(137, 194, 217, 0.22);
}

.message.user {
  align-self: flex-end;
  background: rgba(48, 113, 242, 0.12);
}

.message.system {
  align-self: center;
  background: rgba(20, 50, 89, 0.08);
}

.message-meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  font-size: 12px;
  color: var(--text-subtle);
}

.message-content {
  white-space: pre-wrap;
  word-break: break-word;
  font-family: inherit;
  color: var(--text-main);
}

.message-tag {
  margin-top: 8px;
  display: inline-flex;
  padding: 4px 8px;
  border-radius: 999px;
  font-size: 11px;
  color: var(--navy);
  background: rgba(202, 242, 201, 0.72);
}

.composer {
  padding: 16px 18px 18px;
  border-top: 1px solid rgba(109, 144, 201, 0.12);
  background: rgba(255, 255, 255, 0.98);
}

.composer textarea {
  width: 100%;
  min-height: 92px;
  padding: 12px 14px;
  border: 1px solid rgba(109, 144, 201, 0.24);
  border-radius: 16px;
  resize: none;
  background: #f7faff;
  color: var(--text-main);
}

.composer-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
}

.error-text {
  font-size: 12px;
  color: var(--danger);
}

@keyframes slide-in {
  from {
    opacity: 0;
    transform: translateX(12px);
  }

  to {
    opacity: 1;
    transform: translateX(0);
  }
}

@media screen and (max-width: 768px) {
  .ai-shell {
    right: 12px;
    top: 12px;
  }

  .panel {
    width: min(100vw - 24px, 380px);
    height: min(640px, calc(100vh - 72px));
  }
}
</style>
