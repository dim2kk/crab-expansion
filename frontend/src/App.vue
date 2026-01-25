<template>
  <div class="app">
    <header class="header">
      <div class="header-content">
        <div class="logo">
          <span class="logo-icon">🦀</span>
          <h1>CRAB Expansion</h1>
        </div>
        <div class="header-actions">
          <button @click="refreshToken" class="btn btn-secondary" :disabled="refreshingToken">
            {{ refreshingToken ? 'Обновление...' : '🔑 Обновить токен' }}
          </button>
          <button @click="fetchTests" class="btn btn-primary" :disabled="loading">
            {{ loading ? 'Загрузка...' : '🔄 Обновить данные' }}
          </button>
        </div>
      </div>
    </header>

    <main class="main">
      <div class="container">
        <!-- Статистика -->
        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-value">{{ tests.length }}</div>
            <div class="stat-label">Тестов с активным статусом</div>
          </div>
          <div class="stat-card" v-for="status in statusStats" :key="status.id">
            <div class="stat-value" :style="{ color: status.textColor }">{{ status.count }}</div>
            <div class="stat-label">{{ status.name }}</div>
          </div>
        </div>

        <!-- Фильтры -->
        <div class="filters">
          <div class="filter-group">
            <label>Поиск:</label>
            <input 
              v-model="searchQuery" 
              type="text" 
              placeholder="Введите ключ или название теста..."
              class="search-input"
            />
          </div>
          <div class="filter-group">
            <label>Статус:</label>
            <select v-model="selectedStatus" class="filter-select">
              <option value="">Все статусы</option>
              <option v-for="status in availableStatuses" :key="status.status_id" :value="status.status_id">
                {{ status.name }}
              </option>
            </select>
          </div>
          <div class="filter-group">
            <label class="checkbox-label">
              <input type="checkbox" v-model="filterActive" />
              Только активные
            </label>
          </div>
        </div>

        <!-- Ошибка -->
        <div v-if="error" class="error-banner">
          <span>⚠️ {{ error }}</span>
          <button @click="error = null" class="error-close">✕</button>
        </div>

        <!-- Загрузка -->
        <div v-if="loading" class="loading">
          <div class="spinner"></div>
          <p>Загрузка AB-тестов...</p>
        </div>

        <!-- Таблица тестов -->
        <div v-else class="table-container">
          <table class="tests-table">
            <thead>
              <tr>
                <th @click="sortBy('abtest_key')" class="sortable">
                  Ключ теста
                  <span v-if="sortField === 'abtest_key'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th @click="sortBy('name')" class="sortable">
                  Название
                  <span v-if="sortField === 'name'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th>Статус</th>
                <th>Проект</th>
                <th>Платформы</th>
                <th @click="sortBy('users_distribution_type')" class="sortable">
                  Распределение
                  <span v-if="sortField === 'users_distribution_type'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th>Даты</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="test in filteredTests" :key="test.abtest_id" @click="selectTest(test)" class="test-row">
                <td class="test-key">
                  <code>{{ test.abtest_key }}</code>
                </td>
                <td>
                  <div class="test-name">{{ test.name }}</div>
                  <div class="test-desc" v-if="test.desc">{{ truncate(test.desc, 50) }}</div>
                </td>
                <td>
                  <span 
                    class="status-badge" 
                    :style="{ 
                      backgroundColor: test.status?.background_color, 
                      color: test.status?.text_color 
                    }"
                  >
                    {{ test.status?.short_name || test.status?.name }}
                  </span>
                </td>
                <td>
                  <span class="project-badge">{{ test.project?.short_name || 'N/A' }}</span>
                </td>
                <td>
                  <div class="platforms">
                    <span 
                      v-for="platform in (test.platforms || [])" 
                      :key="platform.platform_id"
                      class="platform-badge"
                    >
                      {{ platform.short_name }}
                    </span>
                  </div>
                </td>
                <td>
                  <span class="distribution-type">{{ test.users_distribution_type || 'N/A' }}</span>
                </td>
                <td class="dates">
                  <div v-if="test.start_at">📅 {{ formatDate(test.start_at) }}</div>
                  <div v-if="test.end_at" class="end-date">→ {{ formatDate(test.end_at) }}</div>
                </td>
              </tr>
              <tr v-if="filteredTests.length === 0">
                <td colspan="7" class="no-data">
                  Нет данных для отображения
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Модальное окно детальной информации -->
        <div v-if="selectedTest" class="modal-overlay" @click.self="selectedTest = null">
          <div class="modal">
            <div class="modal-header">
              <h2>{{ selectedTest.name }}</h2>
              <button @click="selectedTest = null" class="modal-close">✕</button>
            </div>
            <div class="modal-body">
              <div class="detail-grid">
                <div class="detail-item">
                  <label>Ключ:</label>
                  <code>{{ selectedTest.abtest_key }}</code>
                </div>
                <div class="detail-item">
                  <label>ID:</label>
                  <span>{{ selectedTest.abtest_id }}</span>
                </div>
                <div class="detail-item">
                  <label>Статус:</label>
                  <span 
                    class="status-badge" 
                    :style="{ 
                      backgroundColor: selectedTest.status?.background_color, 
                      color: selectedTest.status?.text_color 
                    }"
                  >
                    {{ selectedTest.status?.name }}
                  </span>
                </div>
                <div class="detail-item">
                  <label>Проект:</label>
                  <span>{{ selectedTest.project?.name }}</span>
                </div>
                <div class="detail-item full-width">
                  <label>Описание:</label>
                  <p>{{ selectedTest.desc || 'Нет описания' }}</p>
                </div>
                <div class="detail-item">
                  <label>Дата начала:</label>
                  <span>{{ formatDate(selectedTest.start_at) }}</span>
                </div>
                <div class="detail-item">
                  <label>Дата окончания:</label>
                  <span>{{ formatDate(selectedTest.end_at) }}</span>
                </div>
                <div class="detail-item full-width" v-if="selectedTest.players_groups?.length">
                  <label>Группы игроков:</label>
                  <div class="groups-list">
                    <div v-for="group in selectedTest.players_groups" :key="group.players_group_id" class="group-item">
                      <strong>{{ group.name }}</strong>
                      <span v-if="group.is_referent" class="referent-badge">Референт</span>
                      <p>{{ group.desc }}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>

    <footer class="footer">
      <p>CRAB Expansion v1.0.0 | AB Tests Dashboard</p>
    </footer>
  </div>
</template>

<script>
import axios from 'axios'

// Используем Vite proxy для API запросов (настроен в vite.config.js)
// Пустой путь означает относительные запросы, которые идут через прокси
const API_BASE = ''

export default {
  name: 'App',
  data() {
    return {
      tests: [],
      statuses: {},
      loading: false,
      refreshingToken: false,
      error: null,
      searchQuery: '',
      selectedStatus: '',
      filterActive: true,
      sortField: 'abtest_key',
      sortDirection: 'asc',
      selectedTest: null,
    }
  },
  computed: {
    availableStatuses() {
      return Object.values(this.statuses).sort((a, b) => a.weight - b.weight)
    },
    statusStats() {
      const stats = {}
      this.tests.forEach(test => {
        const statusId = test.status?.status_id
        if (statusId) {
          if (!stats[statusId]) {
            stats[statusId] = {
              id: statusId,
              name: test.status.short_name || test.status.name,
              textColor: test.status.text_color,
              count: 0
            }
          }
          stats[statusId].count++
        }
      })
      return Object.values(stats)
    },
    filteredTests() {
      let result = [...this.tests]
      
      // Поиск
      if (this.searchQuery) {
        const query = this.searchQuery.toLowerCase()
        result = result.filter(test => 
          test.abtest_key?.toLowerCase().includes(query) ||
          test.name?.toLowerCase().includes(query) ||
          test.desc?.toLowerCase().includes(query)
        )
      }
      
      // Фильтр по статусу
      if (this.selectedStatus) {
        result = result.filter(test => test.status?.status_id === parseInt(this.selectedStatus))
      }
      
      // Сортировка
      result.sort((a, b) => {
        let aVal = a[this.sortField] || ''
        let bVal = b[this.sortField] || ''
        
        if (typeof aVal === 'string') aVal = aVal.toLowerCase()
        if (typeof bVal === 'string') bVal = bVal.toLowerCase()
        
        if (aVal < bVal) return this.sortDirection === 'asc' ? -1 : 1
        if (aVal > bVal) return this.sortDirection === 'asc' ? 1 : -1
        return 0
      })
      
      return result
    }
  },
  methods: {
    async fetchTests() {
      this.loading = true
      this.error = null
      try {
        const response = await axios.get(`${API_BASE}/api/abtests`, {
          params: { filter_active: this.filterActive }
        })
        this.tests = response.data.items || []
        this.statuses = response.data.statuses || {}
      } catch (err) {
        this.error = err.response?.data?.detail || 'Ошибка загрузки данных'
        console.error('Fetch error:', err)
      } finally {
        this.loading = false
      }
    },
    async refreshToken() {
      this.refreshingToken = true
      this.error = null
      try {
        await axios.post(`${API_BASE}/api/token/refresh`)
        await this.fetchTests()
      } catch (err) {
        this.error = err.response?.data?.detail || 'Ошибка обновления токена'
      } finally {
        this.refreshingToken = false
      }
    },
    sortBy(field) {
      if (this.sortField === field) {
        this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc'
      } else {
        this.sortField = field
        this.sortDirection = 'asc'
      }
    },
    selectTest(test) {
      this.selectedTest = test
    },
    formatDate(dateStr) {
      if (!dateStr) return 'N/A'
      const date = new Date(dateStr)
      return date.toLocaleDateString('ru-RU', { 
        year: 'numeric', 
        month: 'short', 
        day: 'numeric' 
      })
    },
    truncate(str, length) {
      if (!str) return ''
      return str.length > length ? str.substring(0, length) + '...' : str
    }
  },
  mounted() {
    this.fetchTests()
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: #f8fafc;
  min-height: 100vh;
  color: #1e293b;
}

.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* Header */
.header {
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  padding: 1rem 2rem;
  position: sticky;
  top: 0;
  z-index: 100;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.header-content {
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.logo-icon {
  font-size: 2rem;
}

.logo h1 {
  font-size: 1.5rem;
  font-weight: 600;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.header-actions {
  display: flex;
  gap: 0.75rem;
}

/* Buttons */
.btn {
  padding: 0.625rem 1.25rem;
  border-radius: 8px;
  border: none;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: 0.875rem;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
  background: #f1f5f9;
  color: #475569;
  border: 1px solid #e2e8f0;
}

.btn-secondary:hover:not(:disabled) {
  background: #e2e8f0;
}

/* Main */
.main {
  flex: 1;
  padding: 2rem;
}

.container {
  max-width: 1600px;
  margin: 0 auto;
}

/* Stats Grid */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 1rem;
  margin-bottom: 2rem;
}

.stat-card {
  background: #ffffff;
  border-radius: 12px;
  padding: 1.25rem;
  text-align: center;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.stat-value {
  font-size: 2rem;
  font-weight: 700;
  color: #5b21b6;
}

.stat-label {
  font-size: 0.875rem;
  color: #64748b;
  margin-top: 0.25rem;
}

/* Filters */
.filters {
  background: #ffffff;
  border-radius: 12px;
  padding: 1.25rem;
  margin-bottom: 1.5rem;
  display: flex;
  flex-wrap: wrap;
  gap: 1.5rem;
  align-items: center;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.filter-group label {
  font-size: 0.875rem;
  color: #64748b;
}

.search-input,
.filter-select {
  padding: 0.5rem 1rem;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #1e293b;
  font-size: 0.875rem;
}

.search-input {
  width: 300px;
}

.search-input:focus,
.filter-select:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
}

/* Error Banner */
.error-banner {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  padding: 1rem;
  margin-bottom: 1.5rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #dc2626;
}

.error-close {
  background: none;
  border: none;
  color: #dc2626;
  cursor: pointer;
  font-size: 1.25rem;
}

/* Loading */
.loading {
  text-align: center;
  padding: 4rem;
}

.spinner {
  width: 48px;
  height: 48px;
  border: 3px solid rgba(102, 126, 234, 0.2);
  border-top-color: #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto 1rem;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Table */
.table-container {
  background: #ffffff;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.tests-table {
  width: 100%;
  border-collapse: collapse;
}

.tests-table th,
.tests-table td {
  padding: 1rem;
  text-align: left;
  border-bottom: 1px solid #f1f5f9;
}

.tests-table th {
  background: #f8fafc;
  font-weight: 600;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.tests-table th.sortable {
  cursor: pointer;
  user-select: none;
}

.tests-table th.sortable:hover {
  color: #5b21b6;
}

.test-row {
  cursor: pointer;
  transition: background-color 0.2s;
}

.test-row:hover {
  background: #f8fafc;
}

.test-key code {
  background: #ede9fe;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
  color: #5b21b6;
}

.test-name {
  font-weight: 500;
  color: #1e293b;
}

.test-desc {
  font-size: 0.8rem;
  color: #94a3b8;
  margin-top: 0.25rem;
}

.status-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 500;
}

.project-badge {
  background: #dbeafe;
  color: #1d4ed8;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
}

.platforms {
  display: flex;
  gap: 0.25rem;
}

.platform-badge {
  background: #d1fae5;
  color: #047857;
  padding: 0.125rem 0.5rem;
  border-radius: 4px;
  font-size: 0.7rem;
  font-weight: 500;
  text-transform: uppercase;
}

.distribution-type {
  font-size: 0.875rem;
  color: #64748b;
}

.dates {
  font-size: 0.8rem;
  color: #64748b;
}

.end-date {
  color: #94a3b8;
}

.no-data {
  text-align: center;
  color: #94a3b8;
  padding: 3rem !important;
}

/* Modal */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 2rem;
}

.modal {
  background: #ffffff;
  border-radius: 16px;
  max-width: 800px;
  width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  border: 1px solid #e2e8f0;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.modal-header h2 {
  font-size: 1.25rem;
  font-weight: 600;
  color: #1e293b;
}

.modal-close {
  background: none;
  border: none;
  color: #94a3b8;
  font-size: 1.5rem;
  cursor: pointer;
}

.modal-close:hover {
  color: #475569;
}

.modal-body {
  padding: 1.5rem;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.5rem;
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.detail-item.full-width {
  grid-column: 1 / -1;
}

.detail-item label {
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.detail-item code {
  background: #ede9fe;
  padding: 0.5rem;
  border-radius: 4px;
  font-size: 0.875rem;
  color: #5b21b6;
}

.groups-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.group-item {
  background: #f8fafc;
  padding: 1rem;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.group-item strong {
  color: #1e293b;
}

.group-item p {
  margin-top: 0.5rem;
  font-size: 0.875rem;
  color: #64748b;
}

.referent-badge {
  background: #d1fae5;
  color: #047857;
  padding: 0.125rem 0.5rem;
  border-radius: 4px;
  font-size: 0.7rem;
  margin-left: 0.5rem;
}

/* Footer */
.footer {
  background: #ffffff;
  border-top: 1px solid #e2e8f0;
  padding: 1rem 2rem;
  text-align: center;
  color: #94a3b8;
  font-size: 0.875rem;
}

/* Responsive */
@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    gap: 1rem;
  }
  
  .filters {
    flex-direction: column;
    align-items: stretch;
  }
  
  .search-input {
    width: 100%;
  }
  
  .detail-grid {
    grid-template-columns: 1fr;
  }
  
  .tests-table {
    font-size: 0.8rem;
  }
}
</style>
