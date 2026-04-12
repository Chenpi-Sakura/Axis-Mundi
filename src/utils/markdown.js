import { marked } from 'marked'
import hljs from 'highlight.js'

// 配置 marked 选项
marked.setOptions({
  breaks: true,        // GFM 换行符
  gfm: true,           // 启用 GitHub 风格 Markdown
  highlight: function(code, lang) {
    // 代码高亮处理
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(code, { language: lang }).value
      } catch (err) {
        console.warn('代码高亮失败:', err)
      }
    }
    // 自动检测语言或使用纯文本
    try {
      return hljs.highlightAuto(code).value
    } catch (err) {
      return code
    }
  }
})

/**
 * 解析 Markdown 文本为 HTML
 * @param {string} text - 原始 Markdown 文本
 * @returns {string} - 解析后的 HTML
 */
export function parseMarkdown(text) {
  if (!text) return ''
  try {
    return marked.parse(text)
  } catch (err) {
    console.error('Markdown 解析失败:', err)
    return text
  }
}

/**
 * 增量解析 Markdown（用于流式输出）
 * @param {string} text - 部分 Markdown 文本
 * @returns {string} - 解析后的 HTML
 */
export function parseMarkdownIncremental(text) {
  if (!text) return ''
  try {
    // 流式模式下使用同步解析
    return marked.parse(text)
  } catch (err) {
    console.error('Markdown 增量解析失败:', err)
    return text
  }
}
