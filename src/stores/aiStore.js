import { reactive } from 'vue'
import { DEFAULT_AI_MODE, isRealAiConfigured, requestAiReply, requestAiReplyStream } from '../services/ai'

let messageId = 2

function createTimestamp() {
  return new Date().toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  })
}

function createMessage(role, content, extra = {}) {
  return {
    id: messageId++,
    role,
    content,
    time: createTimestamp(),
    contextType: extra.contextType || '',
    mode: extra.mode || '',
    streaming: extra.streaming || false  // 标记是否正在流式输出
  }
}

export const aiState = reactive({
  isOpen: false,
  mode: DEFAULT_AI_MODE,
  sending: false,
  streaming: false,  // 新增：流式输出状态
  error: '',
  messages: [
    {
      id: 1,
      role: 'assistant',
      content: '我是平台全局 AI 助手。你可以随时提问，也可以从事故、空域或无人机卡片把上下文发给我。',
      time: createTimestamp(),
      contextType: '',
      mode: DEFAULT_AI_MODE,
      streaming: false
    }
  ]
})

// 存储当前正在流式输出的消息 ID
let streamingMessageId = null

export function toggleAiPanel() {
  aiState.isOpen = !aiState.isOpen
}

export function openAiPanel() {
  aiState.isOpen = true
}

export function closeAiPanel() {
  aiState.isOpen = false
}

export function setAiMode(mode) {
  aiState.mode = mode
}

export function resetAiConversation() {
  aiState.messages = [
    {
      id: messageId++,
      role: 'assistant',
      content: '会话已重置。你可以继续提问，或从平台页面发起新的上下文分析。',
      time: createTimestamp(),
      contextType: '',
      mode: aiState.mode,
      streaming: false
    }
  ]
  aiState.error = ''
  streamingMessageId = null
}

/**
 * 流式发送 AI 消息（支持打字机效果）
 */
export async function sendAiMessageStream(content, options = {}) {
  const message = content.trim()

  if (!message || aiState.sending) {
    return
  }

  openAiPanel()
  aiState.error = ''
  
  // 添加用户消息
  aiState.messages.push(createMessage('user', message, {
    contextType: options.context?.type || '',
    mode: aiState.mode
  }))

  // 创建空的 AI 响应消息
  const aiMessage = createMessage('assistant', '', {
    contextType: options.context?.type || '',
    mode: aiState.mode,
    streaming: true
  })
  aiState.messages.push(aiMessage)
  streamingMessageId = aiMessage.id

  aiState.sending = true
  aiState.streaming = true

  try {
    // 使用流式请求
    await requestAiReplyStream({
      messages: aiState.messages,
      context: options.context || null,
      onChunk: (content) => {
        // 更新消息内容
        const targetMsg = aiState.messages.find(m => m.id === streamingMessageId)
        if (targetMsg) {
          targetMsg.content = content
        }
      }
    })
  } catch (error) {
    const messageText = error instanceof Error ? error.message : '未知错误'
    aiState.error = messageText
    
    // 如果已经有部分流式内容，追加错误信息
    const targetMsg = aiState.messages.find(m => m.id === streamingMessageId)
    if (targetMsg && targetMsg.content) {
      targetMsg.content += `\n\n[错误: ${messageText}]`
    } else {
      aiState.messages.push(createMessage('system', `真实 AI 调用失败：${messageText}`))

      if (aiState.mode === 'real') {
        // 尝试回退到模拟模式
        const fallbackReply = await requestAiReply({
          messages: aiState.messages,
          mode: 'mock',
          context: options.context || null
        })

        aiState.messages.push(createMessage('assistant', `[模拟回退]\n${fallbackReply}`, {
          contextType: options.context?.type || '',
          mode: 'mock'
        }))
      }
    }
  } finally {
    // 标记流式输出完成
    const targetMsg = aiState.messages.find(m => m.id === streamingMessageId)
    if (targetMsg) {
      targetMsg.streaming = false
    }
    aiState.sending = false
    aiState.streaming = false
    streamingMessageId = null
  }
}

/**
 * 传统的非流式消息发送
 */
export async function sendAiMessage(content, options = {}) {
  const message = content.trim()

  if (!message || aiState.sending) {
    return
  }

  openAiPanel()
  aiState.error = ''
  aiState.messages.push(createMessage('user', message, {
    contextType: options.context?.type || '',
    mode: aiState.mode
  }))
  aiState.sending = true

  try {
    const reply = await requestAiReply({
      messages: aiState.messages,
      mode: aiState.mode,
      context: options.context || null
    })

    aiState.messages.push(createMessage('assistant', reply, {
      contextType: options.context?.type || '',
      mode: aiState.mode
    }))
  } catch (error) {
    const messageText = error instanceof Error ? error.message : '未知错误'
    aiState.error = messageText
    aiState.messages.push(createMessage('system', `真实 AI 调用失败：${messageText}`))

    if (aiState.mode === 'real') {
      const fallbackReply = await requestAiReply({
        messages: aiState.messages,
        mode: 'mock',
        context: options.context || null
      })

      aiState.messages.push(createMessage('assistant', `[模拟回退]\n${fallbackReply}`, {
        contextType: options.context?.type || '',
        mode: 'mock'
      }))
    }
  } finally {
    aiState.sending = false
  }
}

export function sendAiContext(context) {
  return sendAiMessageStream(context.prompt, { context })
}

export function getAiModeNote() {
  if (aiState.mode === 'real' && !isRealAiConfigured()) {
    return '当前未配置真实 AI 接口，发送后会自动回退到模拟回复。'
  }

  return aiState.mode === 'real'
    ? '真实接口模式已启用。'
    : '模拟模式已启用，适合本地演示。'
}
