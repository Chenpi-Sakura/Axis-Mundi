<template>
  <div class="ai-shell" ref="shellRef">
    <button class="launcher" @click="toggleAiPanel">
      {{ aiState.isOpen ? '收起 AI' : '全局 AI' }}
    </button>

    <aside
      v-if="aiState.isOpen"
      class="panel"
      :style="panelStyle"
      :class="{ 'is-resizing': isResizing }"
    >
      <div class="panel-header">
        <div>
          <h3>天枢 Copilot</h3>
          <p v-if="aiState.streaming" class="streaming-indicator">
            <span class="dot"></span>AI 正在思考...
          </p>
        </div>
        <button class="icon-button" @click="closeAiPanel">×</button>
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
          <!-- Markdown 渲染内容 -->
          <div
            class="message-content markdown-body"
            v-html="renderMarkdown(message.content)"
          ></div>
          <!-- 流式输出时的光标 -->
          <span v-if="message.streaming" class="typing-cursor"></span>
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
          :disabled="aiState.sending"
        />
        <div class="composer-actions">
          <button class="ghost-button" :disabled="aiState.sending" @click="resetAiConversation">清空会话</button>
          <button class="primary-button" :disabled="aiState.sending || !draft.trim()" @click="handleSend">
            {{ aiState.sending ? '发送中...' : '发送' }}
          </button>
        </div>
      </div>

      <!-- 底部边缘拖拽调整器 -->
      <div class="resize-handle resize-bottom" @mousedown="startResize"></div>
      <!-- 右下角拖拽调整器 -->
      <div class="resize-handle resize-corner" @mousedown.stop="startCornerResize"></div>
    </aside>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import {
  aiState,
  closeAiPanel,
  resetAiConversation,
  sendAiMessageStream,
  toggleAiPanel
} from '../../stores/aiStore'
import { parseMarkdown } from '../../utils/markdown'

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
const shellRef = ref(null)

// 面板尺寸控制
const panelWidth = ref(360)
const panelHeight = ref(720)
const minWidth = 300
const maxWidth = 700
const minHeight = 400
const maxHeight = 850

// 拖拽状态
const isResizing = ref(false)
const resizeMode = ref('')  // 'height' | 'corner'

// 初始位置（固定在右侧）
const initialMouseX = ref(0)
const initialMouseY = ref(0)
const initialWidth = ref(0)
const initialHeight = ref(0)

// 存储用户偏好
const STORAGE_KEY = 'ai-panel-prefs'

// 从 localStorage 恢复用户偏好
onMounted(() => {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved) {
    try {
      const prefs = JSON.parse(saved)
      if (prefs.width && prefs.height) {
        panelWidth.value = Math.max(minWidth, Math.min(maxWidth, prefs.width))
        panelHeight.value = Math.max(minHeight, Math.min(maxHeight, prefs.height))
      }
    } catch (e) {
      console.warn('恢复面板尺寸失败:', e)
    }
  }

  // 监听全局鼠标事件
  document.addEventListener('mousemove', handleMouseMove)
  document.addEventListener('mouseup', stopResize)
})

onUnmounted(() => {
  document.removeEventListener('mousemove', handleMouseMove)
  document.removeEventListener('mouseup', stopResize)
})

const panelStyle = computed(() => ({
  width: `${panelWidth.value}px`,
  height: `${panelHeight.value}px`
}))

// Markdown 渲染
function renderMarkdown(content) {
  if (!content) return ''
  return parseMarkdown(content)
}

// 监听消息变化，自动滚动到底部
watch(
  () => aiState.messages.length,
  async () => {
    await nextTick()
    scrollToBottom()
  }
)

watch(
  () => aiState.streaming,
  async (streaming) => {
    if (streaming) {
      await nextTick()
      scrollToBottom()
    }
  }
)

function scrollToBottom() {
  if (messageContainer.value) {
    messageContainer.value.scrollTop = messageContainer.value.scrollHeight
  }
}

function handleSend() {
  const content = draft.value.trim()
  if (!content || aiState.sending) {
    return
  }
  sendAiMessageStream(content)
  draft.value = ''
}

function handleKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    handleSend()
  }
}

// ========== 大小调节 ==========
function startResize(event) {
  isResizing.value = true
  resizeMode.value = 'height'
  initialMouseY.value = event.clientY
  initialHeight.value = panelHeight.value
  event.preventDefault()
}

function startCornerResize(event) {
  isResizing.value = true
  resizeMode.value = 'corner'
  initialMouseX.value = event.clientX
  initialMouseY.value = event.clientY
  initialWidth.value = panelWidth.value
  initialHeight.value = panelHeight.value
  event.preventDefault()
}

function handleMouseMove(event) {
  if (!isResizing.value) return

  if (resizeMode.value === 'height') {
    // 只调整高度
    const deltaY = event.clientY - initialMouseY.value
    panelHeight.value = Math.max(minHeight, Math.min(maxHeight, initialHeight.value + deltaY))
  } else if (resizeMode.value === 'corner') {
    // 同时调整宽度和高度
    const deltaX = event.clientX - initialMouseX.value
    const deltaY = event.clientY - initialMouseY.value
    panelWidth.value = Math.max(minWidth, Math.min(maxWidth, initialWidth.value + deltaX))
    panelHeight.value = Math.max(minHeight, Math.min(maxHeight, initialHeight.value + deltaY))
  }
}

function stopResize() {
  if (isResizing.value) {
    isResizing.value = false
    resizeMode.value = ''
    // 保存用户偏好
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      width: panelWidth.value,
      height: panelHeight.value
    }))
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
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.launcher:hover {
  transform: translateY(-2px);
  box-shadow: 0 22px 36px rgba(20, 50, 89, 0.22);
}

.launcher:active {
  transform: translateY(0);
}

.panel {
  position: absolute;
  right: 0;
  top: 54px;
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

.panel.is-resizing {
  user-select: none;
  cursor: default;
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
  margin: 0;
}

.panel-header p {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-subtle);
}

.streaming-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--navy);
}

.streaming-indicator .dot {
  width: 6px;
  height: 6px;
  background: var(--accent-color);
  border-radius: 50%;
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(0.8); }
}

.icon-button {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(16, 35, 63, 0.08);
  color: var(--text-main);
  border: none;
  cursor: pointer;
  font-size: 18px;
  line-height: 1;
  transition: background 0.2s ease;
}

.icon-button:hover {
  background: rgba(16, 35, 63, 0.15);
}

.ghost-button,
.primary-button {
  padding: 10px 16px;
  border-radius: 999px;
  border: none;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s ease;
}

.ghost-button {
  background: rgba(16, 35, 63, 0.06);
  color: var(--text-main);
}

.ghost-button:hover:not(:disabled) {
  background: rgba(16, 35, 63, 0.1);
}

.primary-button {
  background: var(--accent-gradient);
  color: #ffffff;
}

.primary-button:hover:not(:disabled) {
  filter: brightness(1.1);
}

.primary-button:disabled,
.ghost-button:disabled {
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

.message-container::-webkit-scrollbar {
  width: 6px;
}

.message-container::-webkit-scrollbar-track {
  background: transparent;
}

.message-container::-webkit-scrollbar-thumb {
  background: rgba(109, 144, 201, 0.3);
  border-radius: 3px;
}

.message-container::-webkit-scrollbar-thumb:hover {
  background: rgba(109, 144, 201, 0.5);
}

.message {
  padding: 12px 14px;
  border-radius: 18px;
  max-width: 92%;
  position: relative;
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

/* Markdown 内容样式 */
.message-content {
  word-break: break-word;
  font-family: inherit;
  color: var(--text-main);
  line-height: 1.6;
}

/* 打字机光标 */
.typing-cursor {
  display: inline-block;
  width: 2px;
  height: 1em;
  background: var(--navy);
  margin-left: 2px;
  animation: blink 0.8s infinite;
  vertical-align: text-bottom;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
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
  font-family: inherit;
  font-size: 14px;
  line-height: 1.5;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.composer textarea:focus {
  outline: none;
  border-color: rgba(48, 113, 242, 0.4);
  box-shadow: 0 0 0 3px rgba(48, 113, 242, 0.1);
}

.composer textarea:disabled {
  background: #f0f4f8;
  cursor: not-allowed;
}

.composer-actions {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
}

/* ========== 拖拽调整器 ========== */
/* 底部边缘 - 调整高度 */
.resize-bottom {
  position: absolute;
  left: 10px;
  right: 30px;
  bottom: 0;
  height: 8px;
  cursor: ns-resize;
  z-index: 10;
}

/* 右下角 - 同时调整宽度和高度 */
.resize-corner {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 24px;
  height: 24px;
  cursor: se-resize;
  z-index: 10;
}

.resize-corner::before {
  content: '';
  position: absolute;
  right: 6px;
  bottom: 6px;
  width: 10px;
  height: 10px;
  border-right: 2px solid rgba(109, 144, 201, 0.4);
  border-bottom: 2px solid rgba(109, 144, 201, 0.4);
  transition: border-color 0.2s ease;
}

.resize-corner:hover::before,
.resize-bottom:hover ~ .resize-corner::before {
  border-color: rgba(109, 144, 201, 0.9);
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

/* ========== Markdown 渲染样式 ========== */
.markdown-body {
  font-size: 14px;
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4),
.markdown-body :deep(h5),
.markdown-body :deep(h6) {
  margin-top: 1em;
  margin-bottom: 0.5em;
  font-weight: 600;
  color: var(--text-main);
}

.markdown-body :deep(h1) { font-size: 1.5em; }
.markdown-body :deep(h2) { font-size: 1.3em; }
.markdown-body :deep(h3) { font-size: 1.1em; }
.markdown-body :deep(h4),
.markdown-body :deep(h5),
.markdown-body :deep(h6) { font-size: 1em; }

.markdown-body :deep(p) {
  margin: 0.5em 0;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin: 0.5em 0;
  padding-left: 1.5em;
}

.markdown-body :deep(li) {
  margin: 0.25em 0;
}

.markdown-body :deep(code) {
  background: rgba(48, 113, 242, 0.08);
  padding: 0.2em 0.4em;
  border-radius: 4px;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 0.9em;
  color: var(--navy);
}

.markdown-body :deep(pre) {
  background: #1e1e1e;
  border-radius: 8px;
  padding: 12px;
  margin: 0.8em 0;
  overflow-x: auto;
}

.markdown-body :deep(pre code) {
  background: transparent;
  padding: 0;
  font-size: 13px;
  color: #d4d4d4;
  line-height: 1.5;
}

.markdown-body :deep(blockquote) {
  margin: 0.8em 0;
  padding: 0.5em 1em;
  border-left: 3px solid rgba(48, 113, 242, 0.4);
  background: rgba(48, 113, 242, 0.04);
  color: var(--text-main);
}

.markdown-body :deep(a) {
  color: #3071f2;
  text-decoration: none;
}

.markdown-body :deep(a:hover) {
  text-decoration: underline;
}

.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 0.8em 0;
  font-size: 13px;
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid rgba(109, 144, 201, 0.24);
  padding: 8px 12px;
  text-align: left;
}

.markdown-body :deep(th) {
  background: rgba(48, 113, 242, 0.08);
  font-weight: 600;
}

.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid rgba(109, 144, 201, 0.24);
  margin: 1em 0;
}

.markdown-body :deep(img) {
  max-width: 100%;
  border-radius: 8px;
}

.markdown-body :deep(strong) {
  font-weight: 600;
  color: var(--text-main);
}

.markdown-body :deep(em) {
  font-style: italic;
}

/* ========== highlight.js 代码高亮主题覆盖 ========== */
.markdown-body :deep(.hljs-keyword) { color: #569cd6; }
.markdown-body :deep(.hljs-string) { color: #ce9178; }
.markdown-body :deep(.hljs-number) { color: #b5cea8; }
.markdown-body :deep(.hljs-comment) { color: #6a9955; }
.markdown-body :deep(.hljs-function) { color: #dcdcaa; }
.markdown-body :deep(.hljs-title) { color: #dcdcaa; }
.markdown-body :deep(.hljs-params) { color: #9cdcfe; }
.markdown-body :deep(.hljs-built_in) { color: #4ec9b0; }
.markdown-body :deep(.hljs-literal) { color: #569cd6; }
.markdown-body :deep(.hljs-attr) { color: #9cdcfe; }
.markdown-body :deep(.hljs-variable) { color: #9cdcfe; }

/* ========== 响应式布局 ========== */
@media screen and (max-width: 768px) {
  .ai-shell {
    right: 12px;
    top: 12px;
  }

  .panel {
    width: min(calc(100vw - 24px), 380px) !important;
    height: min(640px, calc(100vh - 72px)) !important;
  }

  .resize-bottom {
    display: none;
  }

  .launcher {
    padding: 10px 16px;
    font-size: 14px;
  }
}
</style>
