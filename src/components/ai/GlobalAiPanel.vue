<template>
  <div class="ai-shell">
    <!-- 圆形可拖动 AI 浮动图标 -->
    <button
      class="launcher"
      :class="{ 'is-open': aiState.isOpen, 'is-thinking': aiState.streaming }"
      :style="launcherStyle"
      @mousedown="startLauncherDrag"
      @click="handleLauncherClick"
      ref="launcherRef"
      title="天枢 Copilot"
    >
      <span class="launcher-ring"></span>
      <svg class="launcher-icon" width="26" height="26" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <!-- AI 星光图标 -->
        <path d="M12 2L13.8 8.2L20 10L13.8 11.8L12 18L10.2 11.8L4 10L10.2 8.2L12 2Z" fill="currentColor"/>
        <circle cx="19" cy="4" r="1.5" fill="currentColor" opacity="0.65"/>
        <circle cx="5" cy="19" r="1.2" fill="currentColor" opacity="0.45"/>
        <circle cx="19" cy="18" r="1" fill="currentColor" opacity="0.35"/>
      </svg>
    </button>

    <!-- AI 对话面板 -->
    <aside
      v-if="aiState.isOpen"
      class="panel"
      :style="panelStyle"
      :class="{ 'is-resizing': isResizing }"
      ref="panelRef"
    >
      <!-- 面板头部 - 可拖动 -->
      <div class="panel-header draggable" @mousedown="startDrag">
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

      <!-- 左侧边缘拖拽调整器 -->
      <div class="resize-handle resize-left" @mousedown.stop="startResizeWidth($event)"></div>
      <!-- 底部边缘拖拽调整器 -->
      <div class="resize-handle resize-bottom" @mousedown.stop="startResizeHeight($event)"></div>
      <!-- 左下角角落拖拽调整器 -->
      <div class="resize-handle resize-corner" @mousedown.stop="startResizeCorner($event)"></div>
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
const launcherRef = ref(null)
const panelRef = ref(null)

// ========== 浮动图标位置 ==========
const LAUNCHER_SIZE = 56
const launcherX = ref(window.innerWidth - LAUNCHER_SIZE - 24)
const launcherY = ref(window.innerHeight - LAUNCHER_SIZE - 88)

// 图标拖拽状态
const launcherIsDragging = ref(false)
const launcherDragged = ref(false)
const launcherInitialMouseX = ref(0)
const launcherInitialMouseY = ref(0)
const launcherInitialX = ref(0)
const launcherInitialY = ref(0)
const DRAG_THRESHOLD = 5

const launcherStyle = computed(() => ({
  left: `${launcherX.value}px`,
  top: `${launcherY.value}px`,
}))

function startLauncherDrag(event) {
  launcherDragged.value = false
  launcherIsDragging.value = true
  launcherInitialMouseX.value = event.clientX
  launcherInitialMouseY.value = event.clientY
  launcherInitialX.value = launcherX.value
  launcherInitialY.value = launcherY.value
}

function handleLauncherClick() {
  if (launcherDragged.value) return // 拖拽结束，不视为点击
  toggleAiPanel()
  // 打开面板时，根据图标位置确定面板默认出现位置
  if (!aiState.isOpen) {
    nextTick(() => {
      alignPanelToLauncher()
    })
  }
}

function alignPanelToLauncher() {
  const vw = window.innerWidth
  const vh = window.innerHeight
  // 面板默认出现在图标左上方
  const preferredRight = vw - launcherX.value - LAUNCHER_SIZE
  const preferredTop = Math.max(54, launcherY.value - panelHeight.value - 12)

  panelRight.value = Math.max(0, Math.min(vw - panelWidth.value - 24, preferredRight))
  panelTop.value = Math.max(54, Math.min(vh - panelHeight.value - 24, preferredTop))
}

// ========== 面板尺寸控制 ==========
const panelWidth = ref(360)
const panelHeight = ref(720)
const minWidth = 300
const maxWidth = 700
const minHeight = 400
const maxHeight = 850

// 面板位置控制
const panelRight = ref(24)
const panelTop = ref(78)

// 拖拽状态
const isResizing = ref(false)
const isDragging = ref(false)
const resizeMode = ref('')

// 初始值
const initialMouseX = ref(0)
const initialMouseY = ref(0)
const initialWidth = ref(0)
const initialHeight = ref(0)
const initialRight = ref(0)
const initialTop = ref(0)

// 存储用户偏好
const STORAGE_KEY = 'ai-panel-prefs'
const LAUNCHER_STORAGE_KEY = 'ai-launcher-prefs'

// 计算最大尺寸（基于窗口大小）
function getMaxDimensions() {
  const viewportWidth = window.innerWidth
  const viewportHeight = window.innerHeight
  return {
    maxWidth: Math.min(700, viewportWidth - 48),
    maxHeight: Math.min(850, viewportHeight - 96)
  }
}

// 从 localStorage 恢复用户偏好
onMounted(() => {
  // 恢复面板偏好
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved) {
    try {
      const prefs = JSON.parse(saved)
      const maxDims = getMaxDimensions()
      if (prefs.width && prefs.height) {
        panelWidth.value = Math.max(minWidth, Math.min(maxDims.maxWidth, prefs.width))
        panelHeight.value = Math.max(minHeight, Math.min(maxDims.maxHeight, prefs.height))
      }
      if (prefs.right !== undefined) {
        panelRight.value = Math.max(0, Math.min(window.innerWidth - panelWidth.value - 24, prefs.right))
      }
      if (prefs.top !== undefined) {
        panelTop.value = Math.max(54, Math.min(window.innerHeight - 100, prefs.top))
      }
    } catch (e) {
      console.warn('恢复面板尺寸失败:', e)
    }
  }

  // 恢复图标位置
  const launcherSaved = localStorage.getItem(LAUNCHER_STORAGE_KEY)
  if (launcherSaved) {
    try {
      const lp = JSON.parse(launcherSaved)
      const vw = window.innerWidth
      const vh = window.innerHeight
      if (lp.x !== undefined && lp.y !== undefined) {
        launcherX.value = Math.max(0, Math.min(vw - LAUNCHER_SIZE, lp.x))
        launcherY.value = Math.max(0, Math.min(vh - LAUNCHER_SIZE, lp.y))
      }
    } catch (e) {
      console.warn('恢复图标位置失败:', e)
    }
  }

  // 监听窗口大小变化
  window.addEventListener('resize', handleWindowResize)

  // 监听全局鼠标事件
  document.addEventListener('mousemove', handleMouseMove)
  document.addEventListener('mouseup', stopInteraction)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleWindowResize)
  document.removeEventListener('mousemove', handleMouseMove)
  document.removeEventListener('mouseup', stopInteraction)
})

const panelStyle = computed(() => ({
  width: `${panelWidth.value}px`,
  height: `${panelHeight.value}px`,
  right: `${panelRight.value}px`,
  top: `${panelTop.value}px`
}))

// 处理窗口大小变化
function handleWindowResize() {
  const maxDims = getMaxDimensions()
  const vw = window.innerWidth
  const vh = window.innerHeight

  panelWidth.value = Math.min(panelWidth.value, maxDims.maxWidth)
  panelHeight.value = Math.min(panelHeight.value, maxDims.maxHeight)
  panelRight.value = Math.max(0, Math.min(vw - panelWidth.value - 24, panelRight.value))
  panelTop.value = Math.max(54, Math.min(vh - panelHeight.value - 24, panelTop.value))

  // 确保图标不超出屏幕
  launcherX.value = Math.max(0, Math.min(vw - LAUNCHER_SIZE, launcherX.value))
  launcherY.value = Math.max(0, Math.min(vh - LAUNCHER_SIZE, launcherY.value))
}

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
  if (!content || aiState.sending) return
  sendAiMessageStream(content)
  draft.value = ''
}

function handleKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    handleSend()
  }
}

// ========== 面板拖动 ==========
function startDrag(event) {
  if (event.target.closest('.icon-button')) return
  isDragging.value = true
  initialMouseX.value = event.clientX
  initialMouseY.value = event.clientY
  initialRight.value = panelRight.value
  initialTop.value = panelTop.value
  event.preventDefault()
}

// ========== 大小调节 ==========
function startResizeHeight(event) {
  isResizing.value = true
  resizeMode.value = 'height'
  initialMouseY.value = event.clientY
  initialHeight.value = panelHeight.value
  event.preventDefault()
}

function startResizeWidth(event) {
  isResizing.value = true
  resizeMode.value = 'width-left'
  initialMouseX.value = event.clientX
  initialWidth.value = panelWidth.value
  event.preventDefault()
}

function startResizeCorner(event) {
  isResizing.value = true
  resizeMode.value = 'corner'
  initialMouseX.value = event.clientX
  initialMouseY.value = event.clientY
  initialWidth.value = panelWidth.value
  initialHeight.value = panelHeight.value
  event.preventDefault()
}

function handleMouseMove(event) {
  const vw = window.innerWidth
  const vh = window.innerHeight

  // 图标拖拽
  if (launcherIsDragging.value) {
    const dx = event.clientX - launcherInitialMouseX.value
    const dy = event.clientY - launcherInitialMouseY.value
    if (Math.abs(dx) > DRAG_THRESHOLD || Math.abs(dy) > DRAG_THRESHOLD) {
      launcherDragged.value = true
    }
    if (launcherDragged.value) {
      launcherX.value = Math.max(0, Math.min(vw - LAUNCHER_SIZE, launcherInitialX.value + dx))
      launcherY.value = Math.max(0, Math.min(vh - LAUNCHER_SIZE, launcherInitialY.value + dy))
    }
    return
  }

  if (isDragging.value) {
    const deltaX = initialMouseX.value - event.clientX
    const deltaY = event.clientY - initialMouseY.value
    panelRight.value = Math.max(0, Math.min(vw - panelWidth.value - 24, initialRight.value + deltaX))
    panelTop.value = Math.max(54, Math.min(vh - panelHeight.value - 24, initialTop.value + deltaY))
  } else if (isResizing.value) {
    const maxDims = getMaxDimensions()
    if (resizeMode.value === 'height') {
      const deltaY = event.clientY - initialMouseY.value
      panelHeight.value = Math.max(minHeight, Math.min(maxDims.maxHeight, initialHeight.value + deltaY))
    } else if (resizeMode.value === 'width-left') {
      const deltaX = initialMouseX.value - event.clientX
      panelWidth.value = Math.max(minWidth, Math.min(maxDims.maxWidth, initialWidth.value + deltaX))
    } else if (resizeMode.value === 'corner') {
      const deltaX = initialMouseX.value - event.clientX
      const deltaY = event.clientY - initialMouseY.value
      panelWidth.value = Math.max(minWidth, Math.min(maxDims.maxWidth, initialWidth.value + deltaX))
      panelHeight.value = Math.max(minHeight, Math.min(maxDims.maxHeight, initialHeight.value + deltaY))
    }
  }
}

function stopInteraction() {
  if (launcherIsDragging.value) {
    launcherIsDragging.value = false
    // 保存图标位置
    localStorage.setItem(LAUNCHER_STORAGE_KEY, JSON.stringify({
      x: launcherX.value,
      y: launcherY.value
    }))
  }

  if (isDragging.value || isResizing.value) {
    isDragging.value = false
    isResizing.value = false
    resizeMode.value = ''
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      width: panelWidth.value,
      height: panelHeight.value,
      right: panelRight.value,
      top: panelTop.value
    }))
  }
}
</script>

<style scoped>
/* 全屏透明遮罩层，不拦截鼠标事件 */
.ai-shell {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 50;
}

/* ========== 圆形浮动图标 ========== */
.launcher {
  position: fixed;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--accent-gradient);
  color: #ffffff;
  border: none;
  cursor: pointer;
  pointer-events: all;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 24px rgba(20, 50, 89, 0.28), 0 2px 6px rgba(20, 50, 89, 0.16);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  user-select: none;
  /* 确保拖拽时光标正确 */
  touch-action: none;
}

.launcher:hover {
  transform: scale(1.08);
  box-shadow: 0 12px 32px rgba(20, 50, 89, 0.34), 0 4px 10px rgba(20, 50, 89, 0.2);
}

.launcher:active {
  transform: scale(0.96);
}

/* 图标打开状态 */
.launcher.is-open {
  box-shadow: 0 8px 28px rgba(48, 113, 242, 0.4), 0 2px 8px rgba(48, 113, 242, 0.2);
}

.launcher.is-open .launcher-icon {
  transform: rotate(20deg) scale(1.1);
}

/* 脉冲光环 - AI 思考中或打开状态 */
.launcher-ring {
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.5);
  opacity: 0;
  transition: opacity 0.3s ease;
  pointer-events: none;
}

.launcher.is-open .launcher-ring,
.launcher.is-thinking .launcher-ring {
  opacity: 1;
  animation: ring-pulse 2s ease-in-out infinite;
}

.launcher.is-thinking .launcher-ring {
  border-color: rgba(255, 255, 255, 0.7);
  animation: ring-pulse 1s ease-in-out infinite;
}

@keyframes ring-pulse {
  0%, 100% {
    transform: scale(1);
    opacity: 0.8;
  }
  50% {
    transform: scale(1.18);
    opacity: 0;
  }
}

.launcher-icon {
  transition: transform 0.3s ease;
  filter: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.15));
}

/* ========== AI 对话面板 ========== */
.panel {
  position: fixed;
  border: 1px solid rgba(109, 144, 201, 0.28);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.97);
  box-shadow: 0 22px 44px rgba(18, 53, 98, 0.18);
  backdrop-filter: blur(16px);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: slide-in 180ms ease-out;
  pointer-events: all;
}

.panel.is-resizing {
  user-select: none;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  padding: 18px 18px 14px;
  border-bottom: 1px solid rgba(109, 144, 201, 0.18);
}

.panel-header.draggable {
  cursor: move;
}

.panel-header.draggable:active {
  cursor: grabbing;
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
.resize-left {
  position: absolute;
  left: 0;
  top: 54px;
  bottom: 8px;
  width: 8px;
  cursor: ew-resize;
  z-index: 10;
}

.resize-left::before {
  content: '';
  position: absolute;
  left: 3px;
  top: 50%;
  transform: translateY(-50%);
  width: 2px;
  height: 40px;
  background: rgba(109, 144, 201, 0.3);
  border-radius: 1px;
  transition: background 0.2s ease;
}

.resize-left:hover::before {
  background: rgba(109, 144, 201, 0.7);
}

.resize-bottom {
  position: absolute;
  left: 10px;
  right: 10px;
  bottom: 0;
  height: 8px;
  cursor: ns-resize;
  z-index: 10;
}

.resize-bottom::before {
  content: '';
  position: absolute;
  left: 50%;
  top: 3px;
  transform: translateX(-50%);
  width: 40px;
  height: 2px;
  background: rgba(109, 144, 201, 0.3);
  border-radius: 1px;
  transition: background 0.2s ease;
}

.resize-bottom:hover::before {
  background: rgba(109, 144, 201, 0.7);
}

.resize-corner {
  position: absolute;
  left: 0;
  bottom: 0;
  width: 20px;
  height: 20px;
  cursor: sw-resize;
  z-index: 11;
}

.resize-corner::before {
  content: '';
  position: absolute;
  left: 4px;
  bottom: 4px;
  width: 10px;
  height: 10px;
  border-left: 2px solid rgba(109, 144, 201, 0.3);
  border-bottom: 2px solid rgba(109, 144, 201, 0.3);
  border-radius: 0 0 0 3px;
  transition: border-color 0.2s ease;
}

.resize-corner:hover::before {
  border-color: rgba(109, 144, 201, 0.7);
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
  .launcher {
    width: 48px;
    height: 48px;
  }

  .panel {
    width: min(calc(100vw - 24px), 380px) !important;
    height: min(640px, calc(100vh - 72px)) !important;
  }

  .resize-bottom,
  .resize-corner {
    display: none;
  }
}
</style>
