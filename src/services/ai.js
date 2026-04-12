const REAL_AI_URL = import.meta.env.VITE_AI_API_URL || ''
const REAL_AI_KEY = import.meta.env.VITE_AI_API_KEY || ''
const AI_MODEL = import.meta.env.VITE_AI_MODEL || 'MiniMax-M2.5'
export const DEFAULT_AI_MODE = import.meta.env.VITE_AI_MODE === 'real' ? 'real' : 'mock'

export function isRealAiConfigured() {
  return Boolean(REAL_AI_URL)
}

function buildMockReply(lastMessage, context) {
  const content = lastMessage.toLowerCase()

  if (context?.type === 'airspace') {
    return [
      '当前地点空域分析完成。',
      '1. 先核验禁飞区命中情况，如果命中禁飞或限飞区域，应切换到审批或地面替代方案。',
      '2. 结合天气假数据看，建议优先安排中低空巡检任务，避免在风力偏大区域做长悬停。',
      '3. 若需要执行任务，可优先指派链路质量和电量更高的无人机，减少返航中断风险。'
    ].join('\n')
  }

  if (context?.type === 'accident') {
    return [
      `已收到事故态势：${context.title}。`,
      '建议先做现场侦察，再根据事故等级分配最近的巡逻无人机和地面资源。',
      '如果存在伤员或拥堵外溢，优先保持上空视频链路稳定，并把应急绕行建议同步给地面指挥。'
    ].join('\n')
  }

  if (context?.type === 'uav') {
    return [
      `已分析无人机 ${context.title}。`,
      '建议重点关注电量、链路质量和当前任务状态三项指标。',
      '如果电量低于 30% 或链路质量持续下降，应优先安排返航或切换备份机执行任务。'
    ].join('\n')
  }

  if (content.includes('事故')) {
    return '针对事故处置场景，建议先确认事故等级、附近禁飞情况和可用无人机数量，再决定侦察、喊话或返航策略。'
  }

  if (content.includes('天气') || content.includes('禁飞')) {
    return '天气和禁飞信息应联合判断：优先排除禁飞区，再根据风力、能见度和任务等级决定是否准飞。'
  }

  if (content.includes('无人机') || content.includes('电量')) {
    return '无人机调度建议优先参考电量、链路质量、当前位置和当前任务状态，避免跨区调机造成响应迟滞。'
  }

  return '我是平台全局 AI 助手。你可以直接问我空域、事故、无人机调度或平台数据看板相关问题，我会按当前上下文给出建议。'
}

async function requestRealAi(messages, context) {
  if (!REAL_AI_URL) {
    throw new Error('未配置 VITE_AI_API_URL，无法调用真实 AI。')
  }

  // 构建系统提示词
  let systemPrompt = '你是平台全局 AI 助手，专注于无人机调度、空域管理、事故处置等场景。请根据用户问题给出专业建议。'
  if (context?.type === 'airspace') {
    systemPrompt = '你正在分析空域态势。请结合禁飞区、天气状况给出飞行建议。'
  } else if (context?.type === 'accident') {
    systemPrompt = '你正在分析事故态势。请给出应急处置和资源调度建议。'
  } else if (context?.type === 'uav') {
    systemPrompt = '你正在分析无人机状态。请给出调度和维护建议。'
  }

  // 转换消息格式为 Anthropic 格式
  const anthropicMessages = messages
    .filter(msg => msg.role !== 'system')
    .map(msg => ({
      role: msg.role === 'assistant' ? 'assistant' : msg.role,
      content: msg.content
    }))

  const response = await fetch(REAL_AI_URL, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${REAL_AI_KEY}`
    },
    body: JSON.stringify({
      model: AI_MODEL,
      max_tokens: 1024,
      system: systemPrompt,
      messages: anthropicMessages
    })
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`真实 AI 接口返回 ${response.status}: ${errorText}`)
  }

  const data = await response.json()
  
  // 解析 Anthropic 格式响应
  let content = ''
  if (data.content && Array.isArray(data.content)) {
    for (const block of data.content) {
      if (block.type === 'text') {
        content += block.text
      }
    }
  } else if (data.content) {
    content = data.content
  }

  if (!content) {
    throw new Error('真实 AI 接口未返回可用的回复字段。')
  }

  return content
}

export async function requestAiReply({ messages, mode, context }) {
  const lastMessage = messages[messages.length - 1]

  if (!lastMessage) {
    return '请先输入问题，我会根据平台上下文给出建议。'
  }

  if (mode === 'real') {
    return requestRealAi(messages, context)
  }

  return buildMockReply(lastMessage.content, context)
}
