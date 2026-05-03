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
        <div class="search-tabs">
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
              :placeholder="activeTab === 'regulations' ? '搜索法规名称、关键词...' : '搜索SOP名称、关键词...'"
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
              <input type="checkbox" v-model="isFuzzy" />
              <span class="toggle-label">RAG模糊搜索</span>
            </label>

            <select v-model="selectedCategory" class="category-select" @change="handleSearch">
              <option value="">全部分类</option>
              <option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option>
            </select>

            <select v-if="activeTab === 'sops'" v-model="selectedDepartment" class="category-select" @change="handleSearch">
              <option value="">全部部门</option>
              <option v-for="dept in departments" :key="dept" :value="dept">{{ dept }}</option>
            </select>
          </div>

          <button class="search-btn" @click="handleSearch">
            <i class="ph ph-magnifying-glass"></i>
            搜索
          </button>
        </div>
      </div>

      <!-- 结果统计 -->
      <div class="results-info">
        <span v-if="!loading && total > 0">
          共找到 <strong>{{ total }}</strong> 条{{ activeTab === 'regulations' ? '法规' : 'SOP' }}
        </span>
        <span v-else-if="!loading">未找到相关{{ activeTab === 'regulations' ? '法规' : 'SOP' }}</span>
      </div>

      <!-- 加载状态 -->
      <div v-if="loading" class="loading-state">
        <div class="spinner"></div>
        <span>加载中...</span>
      </div>

      <!-- 结果列表 -->
      <div v-else-if="results.length > 0" class="results-list">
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
        <p>未找到相关{{ activeTab === 'regulations' ? '法规文件' : 'SOP文档' }}</p>
        <span>尝试调整搜索关键词或筛选条件</span>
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

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { fetchRegulations, fetchRegulationById, fetchSops, fetchSopById, fetchCategories } from '../services/law'

const activeTab = ref('regulations')
const searchKeyword = ref('')
const isFuzzy = ref(false)
const selectedCategory = ref('')
const selectedDepartment = ref('')

const results = ref([])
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

onMounted(async () => {
  await loadCategories()
  await handleSearch()
})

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
  searchKeyword.value = ''
  currentPage.value = 1
  handleSearch()
}

async function handleSearch() {
  loading.value = true
  hasSearched.value = true

  try {
    const params = {
      keyword: searchKeyword.value,
      fuzzy: isFuzzy.value,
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
