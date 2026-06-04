<template>
  <div class="law-database-container">
    <div class="page-container">

      <div class="page-header">
        <div>
          <h2>法规数据库</h2>
          <p>支持关键词搜索和RAG模糊查询，快速定位所需法规和SOP</p>
        </div>
      </div>

      <!-- 搜索区域 -->
      <div class="search-section">
        <div v-if="!isFuzzy" class="search-tabs">
          <button
            :class="['tab-btn', { active: activeTab === 'regulations' }]"
            @click="switchTab('regulations')"
          >
            法规文件
          </button>
          <button
            :class="['tab-btn', { active: activeTab === 'sops' }]"
            @click="switchTab('sops')"
          >
            SOP文档
          </button>
        </div>

        <div class="search-box">
          <div class="search-input-wrapper">
            <i class="ph ph-magnifying-glass search-icon"></i>
            <input
              v-model="searchKeyword"
              type="text"
              class="search-input"
              :placeholder="isFuzzy ? '输入语义检索词（如：无人机禁飞区、飞行高度限制）...' : (activeTab === 'regulations' ? '搜索法规名称、关键词...' : '搜索SOP名称、关键词...')"
              @keyup.enter="handleSearch"
            />
            <button v-if="searchKeyword" class="clear-btn" @click="clearSearch">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
                <line x1="18" y1="6" x2="6" y2="18"/>
                <line x1="6" y1="6" x2="18" y2="18"/>
              </svg>
            </button>
          </div>

          <div class="search-options">
            <label class="fuzzy-toggle">
              <input type="checkbox" v-model="isFuzzy" @change="handleSearch" />
              <span class="toggle-label">RAG 语义检索</span>
            </label>

            <template v-if="isFuzzy">
              <select v-model="ragSourceType" class="category-select" @change="handleSearch">
                <option value="">全部来源</option>
                <option value="regulation">仅法规</option>
                <option value="sop">仅SOP</option>
                <option value="case">仅历史案例</option>
              </select>
            </template>
            <template v-else>
              <select v-model="selectedCategory" class="category-select" @change="handleSearch">
                <option value="">全部分类</option>
                <option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option>
              </select>

              <select v-if="activeTab === 'sops'" v-model="selectedDepartment" class="category-select" @change="handleSearch">
                <option value="">全部部门</option>
                <option v-for="dept in departments" :key="dept" :value="dept">{{ dept }}</option>
              </select>
            </template>

            <button v-if="ragStatus" class="admin-btn" @click="showAdmin = !showAdmin" title="管理操作">
              <i class="ph ph-gear"></i>
            </button>
          </div>

          <button class="search-btn" @click="handleSearch">
            <i class="ph ph-magnifying-glass"></i>
            {{ isFuzzy ? '语义检索' : '搜索' }}
          </button>
        </div>

        <!-- 管理面板 -->
        <div v-if="showAdmin && ragStatus" class="admin-panel">
          <div class="admin-stats">
            <span>法规: <strong>{{ ragStatus.regulations }}</strong></span>
            <span>SOP: <strong>{{ ragStatus.sops }}</strong></span>
            <span>案例: <strong>{{ ragStatus.cases }}</strong></span>
            <span>向量块: <strong>{{ ragStatus.chunks }}</strong></span>
            <span :class="['embed-status', ragStatus.embedding_enabled ? 'on' : 'off']">
              Embedding: {{ ragStatus.embedding_enabled ? '已启用' : '未启用' }}
            </span>
          </div>
          <div class="admin-actions">
            <button class="admin-action-btn" @click="handleReindex">
              <i class="ph ph-arrows-clockwise"></i> 重新索引
            </button>
            <button class="admin-action-btn danger" @click="handleIngest">
              <i class="ph ph-file-arrow-down"></i> 重新摄入 PDF
            </button>
          </div>
        </div>
      </div>

      <!-- 结果统计 -->
      <div class="results-info">
        <span v-if="!loading && total > 0">
          <template v-if="isFuzzy">
            语义检索到 <strong>{{ total }}</strong> 条匹配结果
          </template>
          <template v-else>
            共找到 <strong>{{ total }}</strong> 条{{ activeTab === 'regulations' ? '法规' : 'SOP' }}
          </template>
        </span>
        <span v-else-if="!loading && hasSearched">
          <template v-if="isFuzzy">未检索到相关内容</template>
          <template v-else>未找到相关{{ activeTab === 'regulations' ? '法规' : 'SOP' }}</template>
        </span>
      </div>

      <!-- 加载状态 -->
      <div v-if="loading" class="loading-state">
        <div class="spinner"></div>
        <span>{{ isFuzzy ? '语义检索中...' : '加载中...' }}</span>
      </div>

      <!-- RAG 语义检索结果 -->
      <div v-else-if="isFuzzy && ragResults.length > 0" class="results-list">
        <article
          v-for="item in ragResults"
          :key="`${item.source_type}-${item.chunk_id}`"
          class="rag-item"
          :class="{ 'rag-clickable': item.source_type === 'regulation' || item.source_type === 'sop' }"
          @click="onRagResultClick(item)"
        >
          <div class="rag-header">
            <span class="rag-type-badge" :class="`type-${item.source_type}`">
              {{ ragSourceTypeLabel(item.source_type) }}
            </span>
            <span :class="['sim-badge', similarityClass(item.similarity)]">
              相似度 {{ (item.similarity * 100).toFixed(1) }}%
            </span>
            <h3 class="rag-title">
              {{ item.source?.title || '未知来源' }}
            </h3>
          </div>

          <p class="rag-excerpt">{{ truncate(item.chunk_text, 250) }}</p>

          <div v-if="item.source && item.source.category" class="rag-meta">
            <i class="ph ph-tag"></i>
            <span>{{ item.source.category }}</span>
            <span v-if="item.source.issuing_authority">· {{ item.source.issuing_authority }}</span>
          </div>
        </article>
      </div>

      <!-- 普通搜索结果列表 -->
      <div v-else-if="!isFuzzy && results.length > 0" class="results-list">
        <article
          v-for="item in results"
          :key="item.id"
          class="law-item"
          @click="viewDetail(item.id)"
        >
          <div class="law-header">
            <span v-if="item.category" class="law-category">{{ item.category }}</span>
            <h3 class="law-title">{{ item.title }}</h3>
          </div>

          <div class="law-meta">
            <span v-if="activeTab === 'regulations' && item.issuing_authority" class="meta-item">
              <i class="ph ph-buildings"></i>
              {{ item.issuing_authority }}
            </span>
            <span v-if="activeTab === 'regulations' && item.issue_date" class="meta-item">
              <i class="ph ph-calendar"></i>
              {{ item.issue_date }}
            </span>
            <span v-if="activeTab === 'sops' && item.department" class="meta-item">
              <i class="ph ph-user"></i>
              {{ item.department }}
            </span>
            <span v-if="activeTab === 'sops' && item.version" class="meta-item">
              <i class="ph ph-tag"></i>
              {{ item.version }}
            </span>
          </div>

          <p v-if="item.summary" class="law-summary">{{ item.summary }}</p>

          <div v-if="item.keywords" class="law-keywords">
            <span v-for="kw in formatKeywords(item.keywords)" :key="kw" class="keyword-tag">{{ kw }}</span>
          </div>

          <div class="law-actions">
            <button class="view-btn">
              <i class="ph ph-eye"></i>
              查看详情
            </button>
          </div>
        </article>
      </div>

      <!-- 空状态 -->
      <div v-else-if="!loading && hasSearched" class="empty-state">
        <i class="ph ph-files"></i>
        <p v-if="isFuzzy">未检索到相关内容</p>
        <p v-else>未找到相关{{ activeTab === 'regulations' ? '法规文件' : 'SOP文档' }}</p>
        <span v-if="isFuzzy && ragStatus && ragStatus.chunks === 0">向量索引为空，请点击齿轮按钮触发"重新索引"</span>
        <span v-else>尝试调整搜索关键词或筛选条件</span>
      </div>

      <!-- 分页 -->
      <div v-if="totalPages > 1" class="pagination">
        <button class="page-btn" :disabled="currentPage === 1" @click="goToPage(currentPage - 1)">
          <i class="ph ph-caret-left"></i>
        </button>
        <span class="page-info">{{ currentPage }} / {{ totalPages }}</span>
        <button class="page-btn" :disabled="currentPage === totalPages" @click="goToPage(currentPage + 1)">
          <i class="ph ph-caret-right"></i>
        </button>
      </div>

    </div>

    <!-- 详情弹窗 -->
    <div v-if="showDetail" class="detail-modal" @click.self="closeDetail">
      <div class="detail-content">
        <div class="detail-header">
          <div>
            <span v-if="detailData.category" class="law-category">{{ detailData.category }}</span>
            <h2>{{ detailData.title }}</h2>
          </div>
          <button class="close-btn" @click="closeDetail">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
              <line x1="18" y1="6" x2="6" y2="18"/>
              <line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        <div class="detail-meta">
          <span v-if="activeTab === 'regulations' && detailData.issuing_authority" class="meta-item">
            <i class="ph ph-buildings"></i>
            {{ detailData.issuing_authority }}
          </span>
          <span v-if="activeTab === 'regulations' && detailData.issue_date" class="meta-item">
            <i class="ph ph-calendar"></i>
            发布日期：{{ detailData.issue_date }}
          </span>
          <span v-if="activeTab === 'regulations' && detailData.effective_date" class="meta-item">
            <i class="ph ph-clock"></i>
            生效日期：{{ detailData.effective_date }}
          </span>
          <span v-if="activeTab === 'regulations' && detailData.doc_number" class="meta-item">
            <i class="ph ph-identification-card"></i>
            文号：{{ detailData.doc_number }}
          </span>
          <span v-if="activeTab === 'sops' && detailData.department" class="meta-item">
            <i class="ph ph-user"></i>
            {{ detailData.department }}
          </span>
          <span v-if="activeTab === 'sops' && detailData.version" class="meta-item">
            <i class="ph ph-tag"></i>
            版本：{{ detailData.version }}
          </span>
        </div>

        <div class="detail-body">
          <h4>摘要</h4>
          <p>{{ detailData.summary || '暂无摘要' }}</p>

          <h4 v-if="detailData.content">正文</h4>
          <div v-if="detailData.content" class="content-text">{{ detailData.content }}</div>

          <h4 v-if="detailData.keywords">关键词</h4>
          <div v-if="detailData.keywords" class="detail-keywords">
            <span v-for="kw in formatKeywords(detailData.keywords)" :key="kw" class="keyword-tag">{{ kw }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Toast 通知 -->
    <transition name="toast-fade">
      <div v-if="toast.show" :class="['toast', `toast-${toast.type}`]">
        <i :class="['ph', toast.type === 'success' ? 'ph-check-circle' : 'ph-warning-circle']"></i>
        <span>{{ toast.message }}</span>
      </div>
    </transition>

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  fetchRegulations, fetchRegulationById, fetchSops, fetchSopById, fetchCategories,
  searchRAG, reindexRAG, ingestRAG, getRAGStatus
} from '../services/law'

const activeTab = ref('regulations')
const searchKeyword = ref('')
const isFuzzy = ref(false)
const selectedCategory = ref('')
const selectedDepartment = ref('')
const ragSourceType = ref('')

const results = ref([])
const ragResults = ref([])
const loading = ref(false)
const hasSearched = ref(false)

const categories = ref([])
const departments = ref([])

const currentPage = ref(1)
const pageSize = 10

const total = ref(0)
const totalPages = computed(() => Math.ceil(total.value / pageSize))

const showDetail = ref(false)
const detailData = ref({})

const toast = ref({ show: false, type: 'info', message: '' })

const ragStatus = ref(null)
const showAdmin = ref(false)

onMounted(async () => {
  await loadCategories()
  await loadRagStatus()
  await handleSearch()
})

function showToast(type, message, duration = 3000) {
  toast.value = { show: true, type, message }
  setTimeout(() => { toast.value.show = false }, duration)
}

async function loadRagStatus() {
  try {
    ragStatus.value = await getRAGStatus()
  } catch (error) {
    console.error('获取 RAG 状态失败:', error)
  }
}

function ragSourceTypeLabel(type) {
  return { regulation: '法规', sop: 'SOP', case: '历史案例' }[type] || type
}

function similarityClass(sim) {
  if (sim >= 0.7) return 'sim-high'
  if (sim >= 0.5) return 'sim-mid'
  return 'sim-low'
}

function truncate(text, max = 200) {
  if (!text) return ''
  if (text.length <= max) return text
  return text.slice(0, max) + '…'
}

async function onRagResultClick(item) {
  if (item.source_type === 'regulation') {
    try {
      detailData.value = await fetchRegulationById(item.source_id)
      showDetail.value = true
    } catch (e) { console.error(e) }
  } else if (item.source_type === 'sop') {
    try {
      detailData.value = await fetchSopById(item.source_id)
      showDetail.value = true
    } catch (e) { console.error(e) }
  }
}

async function handleReindex() {
  try {
    const result = await reindexRAG()
    showToast('success', `重新索引完成: regulations=${result.counts.regulations}, sops=${result.counts.sops}, cases=${result.counts.cases || 0}`)
    await loadRagStatus()
  } catch (error) {
    showToast('error', '重新索引失败: ' + error.message)
  }
}

async function handleIngest() {
  if (!confirm('确认要清空现有法规数据并重新从 data/ 目录摄入 PDF 吗？')) return
  try {
    const result = await ingestRAG(true)
    showToast('success', `PDF 摄入完成: ingested=${result.ingested.length}, skipped=${result.skipped.length}`)
    await loadRagStatus()
  } catch (error) {
    showToast('error', 'PDF 摄入失败: ' + error.message)
  }
}

async function loadCategories() {
  try {
    const data = await fetchCategories()
    categories.value = data.regulation_categories || []
    departments.value = data.departments || []
  } catch (error) {
    console.error('获取分类失败:', error)
  }
}

function switchTab(tab) {
  activeTab.value = tab
  selectedCategory.value = ''
  selectedDepartment.value = ''
  ragSourceType.value = ''
  searchKeyword.value = ''
  currentPage.value = 1
  ragResults.value = []
  handleSearch()
}

async function handleSearch() {
  loading.value = true
  hasSearched.value = true

  if (isFuzzy.value) {
    try {
      const data = await searchRAG({
        query: searchKeyword.value || '无人机',
        topK: 10,
        sourceType: ragSourceType.value
      })
      ragResults.value = data.items || []
      results.value = []
      total.value = ragResults.value.length
    } catch (error) {
      console.error('RAG 检索失败:', error)
      ragResults.value = []
      total.value = 0
      showToast('error', 'RAG 检索失败: ' + error.message)
    } finally {
      loading.value = false
    }
    return
  }

  try {
    const params = {
      keyword: searchKeyword.value,
      fuzzy: false,
      category: selectedCategory.value,
      limit: pageSize,
      offset: (currentPage.value - 1) * pageSize
    }

    if (activeTab.value === 'sops') {
      params.department = selectedDepartment.value
    }

    const data = activeTab.value === 'regulations'
      ? await fetchRegulations(params)
      : await fetchSops(params)

    results.value = data.items
    ragResults.value = []
    total.value = data.total
  } catch (error) {
    console.error('搜索失败:', error)
    results.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function clearSearch() {
  searchKeyword.value = ''
  handleSearch()
}

function formatKeywords(keywords) {
  if (!keywords) return []
  return keywords.split(/[,，]/).map(k => k.trim()).filter(k => k)
}

async function viewDetail(id) {
  try {
    detailData.value = activeTab.value === 'regulations'
      ? await fetchRegulationById(id)
      : await fetchSopById(id)
    showDetail.value = true
  } catch (error) {
    console.error('获取详情失败:', error)
  }
}

function closeDetail() {
  showDetail.value = false
  detailData.value = {}
}

function goToPage(page) {
  if (page >= 1 && page <= totalPages.value) {
    currentPage.value = page
    handleSearch()
  }
}
</script>

<style scoped>
.page-container {
  width: 70%;
  margin: 0 auto;
}

.law-database-container {
  width: 100%;
  height: 100%;
  padding: 26px;
  overflow-y: auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  font-size: 30px;
  color: var(--text-main);
}

.page-header p {
  margin-top: 8px;
  color: var(--text-subtle);
}

.search-section {
  background: var(--panel-bg);
  border-radius: 22px;
  border: 1px solid var(--panel-border);
  box-shadow: var(--panel-shadow);
  padding: 20px;
  margin-bottom: 20px;
}

.search-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
  border-bottom: 1px solid var(--panel-border);
  padding-bottom: 12px;
}

.tab-btn {
  padding: 10px 20px;
  border: none;
  background: transparent;
  color: var(--text-subtle);
  font-size: 15px;
  cursor: pointer;
  border-radius: 12px;
  transition: all 0.2s;
}

.tab-btn.active {
  background: #3b82f6;
  color: #ffffff;
}

.tab-btn:hover:not(.active) {
  background: rgba(59, 130, 246, 0.1);
}

.search-box {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}

.search-input-wrapper {
  flex: 1;
  min-width: 280px;
  position: relative;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 14px;
  font-size: 18px;
  color: var(--text-subtle);
}

.search-input {
  width: 100%;
  padding: 12px 40px;
  border: 1px solid var(--panel-border);
  border-radius: 14px;
  font-size: 15px;
  background: rgba(16, 35, 63, 0.02);
  transition: all 0.2s;
}

.search-input:focus {
  outline: none;
  border-color: #3b82f6;
  background: #ffffff;
}

.clear-btn {
  position: absolute;
  right: 10px;
  padding: 4px;
  border: none;
  background: transparent;
  color: var(--text-subtle);
  cursor: pointer;
  border-radius: 50%;
}

.clear-btn svg {
  width: 14px;
  height: 14px;
  pointer-events: none;
}

.clear-btn:hover {
  background: rgba(0, 0, 0, 0.05);
}

.search-options {
  display: flex;
  gap: 12px;
  align-items: center;
}

.fuzzy-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  font-size: 14px;
  color: var(--text-subtle);
}

.fuzzy-toggle input {
  width: 16px;
  height: 16px;
  accent-color: #3b82f6;
}

.toggle-label {
  white-space: nowrap;
}

.category-select {
  padding: 10px 14px;
  border: 1px solid var(--panel-border);
  border-radius: 12px;
  font-size: 14px;
  background: #ffffff;
  color: var(--text-main);
  cursor: pointer;
}

.search-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 20px;
  border: none;
  border-radius: 14px;
  background: #3b82f6;
  color: #ffffff;
  font-size: 15px;
  cursor: pointer;
  transition: background 0.2s;
}

.search-btn:hover {
  background: #2563eb;
}

.results-info {
  padding: 12px 0;
  font-size: 14px;
  color: var(--text-subtle);
}

.results-info strong {
  color: #3b82f6;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 0;
  gap: 12px;
  color: var(--text-subtle);
}

.spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--panel-border);
  border-top-color: #3b82f6;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.law-item {
  background: var(--panel-bg);
  border-radius: 18px;
  border: 1px solid var(--panel-border);
  box-shadow: var(--panel-shadow);
  padding: 20px;
  cursor: pointer;
  transition: all 0.2s;
}

.law-item:hover {
  border-color: #3b82f6;
  transform: translateY(-2px);
}

.law-header {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 10px;
}

.law-category {
  flex-shrink: 0;
  padding: 4px 10px;
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
  font-size: 12px;
  border-radius: 8px;
}

.law-title {
  font-size: 17px;
  color: var(--text-main);
  line-height: 1.4;
  margin: 0;
}

.law-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 10px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--text-subtle);
}

.meta-item i {
  font-size: 14px;
}

.law-summary {
  font-size: 14px;
  color: var(--text-subtle);
  line-height: 1.6;
  margin: 10px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.law-keywords {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.keyword-tag {
  padding: 4px 10px;
  background: rgba(16, 35, 63, 0.05);
  color: var(--text-subtle);
  font-size: 12px;
  border-radius: 8px;
}

.law-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--panel-border);
}

.view-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 14px;
  border: none;
  background: #3b82f6;
  color: #ffffff;
  font-size: 13px;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s;
}

.view-btn:hover {
  background: #2563eb;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 0;
  color: var(--text-subtle);
}

.empty-state i {
  font-size: 48px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-state p {
  font-size: 16px;
  margin-bottom: 4px;
}

.empty-state span {
  font-size: 14px;
  opacity: 0.7;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-top: 24px;
}

.page-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--panel-border);
  background: var(--panel-bg);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}

.page-btn:hover:not(:disabled) {
  border-color: #3b82f6;
  color: #3b82f6;
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-info {
  font-size: 14px;
  color: var(--text-subtle);
}

.detail-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 20px;
}

.detail-content {
  background: #ffffff;
  border-radius: 22px;
  width: 100%;
  max-width: 800px;
  max-height: 80vh;
  overflow-y: auto;
  padding: 24px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}

.detail-header .law-category {
  margin-bottom: 8px;
}

.detail-header h2 {
  font-size: 22px;
  color: var(--text-main);
  margin: 0;
}

.close-btn {
  padding: 8px;
  border: none;
  background: transparent;
  cursor: pointer;
  border-radius: 50%;
  color: var(--text-subtle);
}

.close-btn svg {
  width: 16px;
  height: 16px;
  pointer-events: none;
}

.close-btn:hover {
  background: rgba(0, 0, 0, 0.05);
}

.detail-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  padding: 16px;
  background: rgba(16, 35, 63, 0.02);
  border-radius: 14px;
  margin-bottom: 20px;
}

.detail-body h4 {
  font-size: 15px;
  color: var(--text-main);
  margin: 20px 0 10px;
}

.detail-body h4:first-child {
  margin-top: 0;
}

.detail-body p {
  font-size: 14px;
  color: var(--text-subtle);
  line-height: 1.8;
}

.content-text {
  font-size: 14px;
  color: var(--text-main);
  line-height: 1.8;
  padding: 16px;
  background: rgba(16, 35, 63, 0.02);
  border-radius: 12px;
  white-space: pre-wrap;
}

.detail-keywords {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* ========== RAG 检索结果样式 ========== */
.rag-item {
  background: var(--panel-bg);
  border-radius: 18px;
  border: 1px solid var(--panel-border);
  box-shadow: var(--panel-shadow);
  padding: 18px 20px;
  transition: all 0.2s;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.rag-item.rag-clickable {
  cursor: pointer;
}
.rag-item.rag-clickable:hover {
  border-color: #3b82f6;
  transform: translateY(-1px);
}

.rag-header {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.rag-type-badge {
  display: inline-block;
  padding: 3px 10px;
  font-size: 12px;
  border-radius: 8px;
  font-weight: 500;
}
.rag-type-badge.type-regulation {
  background: rgba(59, 130, 246, 0.12);
  color: #3b82f6;
}
.rag-type-badge.type-sop {
  background: rgba(16, 185, 129, 0.12);
  color: #10b981;
}
.rag-type-badge.type-case {
  background: rgba(245, 158, 11, 0.12);
  color: #f59e0b;
}

.sim-badge {
  display: inline-block;
  padding: 3px 10px;
  font-size: 12px;
  border-radius: 8px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.sim-badge.sim-high {
  background: rgba(16, 185, 129, 0.15);
  color: #059669;
}
.sim-badge.sim-mid {
  background: rgba(245, 158, 11, 0.15);
  color: #d97706;
}
.sim-badge.sim-low {
  background: rgba(107, 114, 128, 0.12);
  color: #6b7280;
}

.rag-title {
  flex: 1;
  font-size: 15px;
  color: var(--text-main);
  margin: 0;
  font-weight: 500;
  min-width: 0;
}

.rag-excerpt {
  font-size: 14px;
  color: var(--text-subtle);
  line-height: 1.7;
  background: rgba(16, 35, 63, 0.02);
  padding: 12px 14px;
  border-radius: 10px;
  border-left: 3px solid #3b82f6;
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.rag-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-subtle);
}
.rag-meta i {
  font-size: 14px;
}

/* ========== 管理面板 ========== */
.admin-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border: 1px solid var(--panel-border);
  background: var(--panel-bg);
  color: var(--text-subtle);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 18px;
}
.admin-btn:hover {
  border-color: #3b82f6;
  color: #3b82f6;
}

.admin-panel {
  margin-top: 14px;
  padding: 14px 16px;
  background: rgba(59, 130, 246, 0.04);
  border: 1px solid rgba(59, 130, 246, 0.2);
  border-radius: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.admin-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--text-subtle);
}
.admin-stats strong {
  color: var(--text-main);
  font-weight: 600;
  margin-left: 2px;
}
.embed-status.on { color: #059669; }
.embed-status.off { color: #dc2626; }

.admin-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.admin-action-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border: 1px solid var(--panel-border);
  background: var(--panel-bg);
  color: var(--text-main);
  border-radius: 10px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}
.admin-action-btn:hover {
  border-color: #3b82f6;
  color: #3b82f6;
}
.admin-action-btn.danger {
  border-color: rgba(220, 38, 38, 0.3);
  color: #dc2626;
}
.admin-action-btn.danger:hover {
  background: rgba(220, 38, 38, 0.05);
  border-color: #dc2626;
}

/* ========== Toast 通知 ========== */
.toast {
  position: fixed;
  top: 24px;
  right: 24px;
  z-index: 2000;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 18px;
  border-radius: 12px;
  background: #ffffff;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  font-size: 14px;
  color: var(--text-main);
  border: 1px solid var(--panel-border);
}
.toast i {
  font-size: 18px;
}
.toast-success { border-left: 4px solid #10b981; }
.toast-success i { color: #10b981; }
.toast-error { border-left: 4px solid #dc2626; }
.toast-error i { color: #dc2626; }
.toast-info { border-left: 4px solid #3b82f6; }
.toast-info i { color: #3b82f6; }

.toast-fade-enter-active,
.toast-fade-leave-active {
  transition: all 0.3s ease;
}
.toast-fade-enter-from,
.toast-fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

@media screen and (max-width: 768px) {
  .page-container {
    width: 100%;
  }

  .search-box {
    flex-direction: column;
    align-items: stretch;
  }

  .search-input-wrapper {
    min-width: 100%;
  }

  .search-options {
    flex-wrap: wrap;
  }

  .detail-modal {
    padding: 10px;
  }

  .detail-content {
    max-height: 90vh;
    padding: 16px;
  }
}
</style>
