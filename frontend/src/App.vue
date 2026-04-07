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
              <input type="checkbox" v-model="onlyRunning" />
              Только запущенные тесты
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
                  Тест
                  <span v-if="sortField === 'abtest_key'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th>Статус</th>
                <th @click="sortBy('users_distribution_type')" class="sortable">
                  Тип распределения
                  <span v-if="sortField === 'users_distribution_type'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th @click="sortBy('start_at')" class="sortable">
                  Дата старта
                  <span v-if="sortField === 'start_at'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th @click="sortBy('end_at')" class="sortable">
                  Дата завершения
                  <span v-if="sortField === 'end_at'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th>DAU</th>
                <th>Можно пересекать</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="test in filteredTests" :key="test.abtest_id" @click="selectTest(test)" class="test-row" :class="{ 'row-expired': isExpired(test) || isOverdueStart(test), 'row-recruiting': !isExpired(test) && !isOverdueStart(test) && test.status?.name === 'Запущен' && isRecruiting(test), 'row-running': !isExpired(test) && !isOverdueStart(test) && test.status?.name === 'Запущен' && !isRecruiting(test) }">
                <td class="test-key-name">
                  <code>{{ test.abtest_key }}</code>
                  <div class="test-name">{{ test.name }}</div>
                </td>
                <td>
                  <div class="status-platforms">
                    <span 
                      class="status-badge" 
                      :style="{ 
                        backgroundColor: test.status?.background_color, 
                        color: test.status?.text_color 
                      }"
                    >
                      {{ test.status?.short_name || test.status?.name }}
                    </span>
                    <span 
                      v-for="platform in (test.platforms || [])" 
                      :key="platform.platform_id"
                      class="platform-icon"
                      :title="formatPlatform(platform.short_name)"
                      v-html="platformIcon(platform.short_name)"
                    ></span>
                  </div>
                </td>
                <td>
                  <span class="distribution-type">{{ test.users_distribution_type || 'N/A' }}</span>
                </td>
                <td class="dates">
                  <div v-if="test.start_at">{{ formatDate(test.start_at, test.users_distribution_type) }}</div>
                  <div v-if="isOverdueStart(test)" class="expired-hint">должно быть запущено!</div>
                  <div v-else-if="startingSoon(test)" :class="isConfigSent(test) ? 'soon-hint-ok' : 'soon-hint'">через {{ startingSoonText(test) }}</div>
                  <div v-else-if="isRecruiting(test)" class="recruit-hint">набор до {{ formatDate(test.recruit.end_at, test.users_distribution_type) }}<br>еще {{ recruitRemaining(test) }}</div>
                </td>
                <td class="dates">
                  <div v-if="test.end_at">{{ formatDate(test.end_at, test.users_distribution_type) }}</div>
                  <div v-if="test.status?.name === 'Запущен' && isExpired(test)" class="expired-hint">уже завершено!</div>
                  <div v-else-if="test.status?.name === 'Запущен' && test.end_at && testRemaining(test)" class="recruit-hint">осталось {{ testRemaining(test) }}</div>
                </td>
                <td class="dau-cell" :class="{ 'has-tooltip': dauData[test.abtest_key] }">
                  <template v-if="dauData[test.abtest_key]">
                    <div>{{ formatNumber(dauData[test.abtest_key].dau) }}</div>
                    <div class="dau-date">{{ formatDauDate(dauData[test.abtest_key].date, true) }}</div>
                    <div class="dau-tooltip">
                      <svg 
                        v-if="dauData[test.abtest_key].history?.length > 1"
                        class="dau-sparkline"
                        :viewBox="'0 0 120 32'"
                        preserveAspectRatio="none"
                      >
                        <path :d="sparklinePath(dauData[test.abtest_key].history, 120, 32)" fill="none" stroke="rgba(102,126,234,0.5)" stroke-width="1.5"/>
                        <path :d="sparklineArea(dauData[test.abtest_key].history, 120, 32)" fill="rgba(102,126,234,0.1)" stroke="none"/>
                        <circle 
                          :cx="sparklineLastPoint(dauData[test.abtest_key].history, 120, 32).x" 
                          :cy="sparklineLastPoint(dauData[test.abtest_key].history, 120, 32).y" 
                          r="2.5" 
                          fill="#667eea"
                        />
                      </svg>
                      <div class="dau-tooltip-header">Данные на {{ formatDauDate(dauData[test.abtest_key].date) }}</div>
                      <div class="dau-tooltip-row dau-tooltip-total">
                        <span>Всего в тесте:</span>
                        <span>{{ formatNumber(dauData[test.abtest_key].dau) }}</span>
                      </div>
                      <div 
                        v-for="(value, group) in dauData[test.abtest_key].groups" 
                        :key="group" 
                        class="dau-tooltip-row"
                      >
                        <span>{{ group }}:</span>
                        <span>{{ formatNumber(value) }}</span>
                      </div>
                    </div>
                  </template>
                  <span v-else class="dau-na">N/A</span>
                </td>
                <td class="crossable-cell" @click.stop>
                  <input 
                    type="checkbox" 
                    :checked="extraSettings[test.abtest_key]?.crossable"
                    @change="updateExtra(test.abtest_key, 'crossable', $event.target.checked)"
                    class="crossable-checkbox"
                  />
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
                <div class="detail-item full-width">
                  <a 
                    :href="'https://crab.playrix.com/details/gs/' + selectedTest.abtest_key" 
                    target="_blank" 
                    class="test-key-link"
                  >{{ selectedTest.abtest_key }}</a>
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
                  <label>Тип распределения:</label>
                  <span>{{ selectedTest.users_distribution_type || 'N/A' }}</span>
                </div>
                <div class="detail-item full-width" v-if="selectedTest.desc">
                  <label>Описание:</label>
                  <p>{{ selectedTest.desc }}</p>
                </div>
                <div class="detail-item">
                  <label>Дата начала:</label>
                  <span>{{ formatDate(selectedTest.start_at, selectedTest.users_distribution_type) }}</span>
                </div>
                <div class="detail-item">
                  <label>Дата окончания:</label>
                  <span>{{ formatDate(selectedTest.end_at, selectedTest.users_distribution_type) }}</span>
                </div>
                <div class="detail-item full-width" v-if="selectedTest.players_groups?.length">
                  <label>Группы игроков:</label>
                  <div class="groups-compact">
                    <div v-for="group in selectedTest.players_groups" :key="group.players_group_id" class="group-line">
                      <strong>{{ group.name }}</strong><span v-if="group.is_referent" class="ref-tag"> (реф)</span><span v-if="group.desc" class="group-desc"> — {{ group.desc }}</span>
                    </div>
                  </div>
                </div>
                <div class="detail-item full-width conflicts-block">
                  <label>Не пересекать с тестами: <span v-if="conflictingTests.length" class="copy-btn" @click.stop="copyToClipboard(conflictingTests.map(t => t.key).join('\n'))" title="Скопировать все">&#x2398;</span></label>
                  <div v-if="conflictingTests.length" class="conflicts-list">
                    <div v-for="item in conflictingTests" :key="item.key" class="conflict-row">
                      <span v-if="item.status === 'missing_in_config'" class="conflict-indicator missing" title="Рассчитано по датам, но не указано в конфиге теста">&#x26A0;</span>
                      <span v-else-if="item.status === 'extra_in_config'" class="conflict-indicator extra" title="Указано в конфиге, но по датам пересечения нет">&#x2753;</span>
                      <span v-else class="conflict-indicator ok">&#x2714;</span>
                      <a 
                        :href="'https://crab.playrix.com/details/gs/' + item.key" 
                        target="_blank" 
                        class="conflict-key"
                      >{{ item.key }}</a>
                      <span class="copy-btn" @click.stop="copyToClipboard(item.key)" title="Скопировать">&#x2398;</span>
                    </div>
                  </div>
                  <span v-else class="no-conflicts">Нет пересечений</span>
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

// Группы статусов для умной сортировки
// Группа 0 — подготовительные статусы (отображаются первыми)
// Группа 1 — активные статусы (отображаются после подготовительных)
// Группа 2 — все остальные
const STATUS_GROUP = {
  'Новый': 0,
  'Подготовка': 0,
  'Черновик': 0,
  'Отправлен в QA': 0,
  'Анализ': 1,
  'Запущен': 1,
}

function getStatusGroup(test) {
  const name = test.status?.name || ''
  return STATUS_GROUP[name] ?? 2
}

export default {
  name: 'App',
  data() {
    return {
      tests: [],
      allTests: [],
      statuses: {},
      loading: false,
      refreshingToken: false,
      error: null,
      searchQuery: '',
      selectedStatus: '',
      onlyRunning: false,
      sortField: 'smart',
      sortDirection: 'asc',
      selectedTest: null,
      extraSettings: {},
      dauData: {},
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
      
      // Фильтр «Только запущенные тесты» — скрываем Новый (1), Черновик (85), Подготовка (8)
      if (this.onlyRunning) {
        const hiddenStatusIds = new Set([1, 85, 8])
        result = result.filter(test => !hiddenStatusIds.has(test.status?.status_id))
      }

      // Фильтр по статусу
      if (this.selectedStatus) {
        result = result.filter(test => test.status?.status_id === parseInt(this.selectedStatus))
      }
      
      // Сортировка
      if (this.sortField === 'smart') {
        // Умная сортировка: по группе статуса, затем по дате старта внутри группы
        result.sort((a, b) => {
          const groupA = getStatusGroup(a)
          const groupB = getStatusGroup(b)
          if (groupA !== groupB) return groupA - groupB

          // Внутри одной группы — по дате старта (новые сверху)
          const dateA = a.start_at ? new Date(a.start_at).getTime() : 0
          const dateB = b.start_at ? new Date(b.start_at).getTime() : 0
          return dateB - dateA
        })
      } else {
        result.sort((a, b) => {
          let aVal = a[this.sortField] || ''
          let bVal = b[this.sortField] || ''
          
          if (typeof aVal === 'string') aVal = aVal.toLowerCase()
          if (typeof bVal === 'string') bVal = bVal.toLowerCase()
          
          if (aVal < bVal) return this.sortDirection === 'asc' ? -1 : 1
          if (aVal > bVal) return this.sortDirection === 'asc' ? 1 : -1
          return 0
        })
      }
      
      return result
    },
    conflictingTests() {
      if (!this.selectedTest) return []
      const sel = this.selectedTest

      // Берём период набора (recruit) целевого теста
      const recruitStart = sel.recruit?.start_at ? new Date(sel.recruit.start_at).getTime() : null
      const recruitEnd = sel.recruit?.end_at ? new Date(sel.recruit.end_at).getTime() : null

      // Расчётный список: тесты, с которыми нельзя пересекать по датам
      const calculatedKeys = new Set()
      if (recruitStart) {
        this.allTests.forEach(test => {
          if (test.abtest_key === sel.abtest_key) return
          if (this.extraSettings[test.abtest_key]?.crossable) return

          const tStart = test.start_at ? new Date(test.start_at).getTime() : null
          const tEnd = test.end_at ? new Date(test.end_at).getTime() : null
          if (!tStart) return

          const aEnd = recruitEnd || Infinity
          const bEnd = tEnd || Infinity
          if (recruitStart < bEnd && tStart < aEnd) {
            calculatedKeys.add(test.abtest_key)
          }
        })
      }

      // Фактический blacklist из dynamic_config.abtest_bl
      const configBl = sel.dynamic_config?.abtest_bl || []
      const configKeys = new Set(configBl.map(item => item.abtest_key))

      // Объединяем оба списка
      const allKeys = new Set([...calculatedKeys, ...configKeys])
      const result = []

      allKeys.forEach(key => {
        const inCalc = calculatedKeys.has(key)
        const inConfig = configKeys.has(key)
        let status = 'ok'              // есть и там, и там
        if (inCalc && !inConfig) {
          status = 'missing_in_config' // рассчитали, но не указан в конфиге
        } else if (!inCalc && inConfig) {
          status = 'extra_in_config'   // указан в конфиге, но по расчёту не нужен
        }
        result.push({ key, status })
      })

      // Сортировка: сначала проблемные, потом ОК
      result.sort((a, b) => {
        const order = { missing_in_config: 0, extra_in_config: 1, ok: 2 }
        return (order[a.status] ?? 9) - (order[b.status] ?? 9)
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
          params: { filter_active: true }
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
    async fetchAllTests() {
      try {
        const response = await axios.get(`${API_BASE}/api/abtests`, {
          params: { filter_active: false }
        })
        this.allTests = response.data.items || []
      } catch (err) {
        console.error('Fetch all tests error:', err)
      }
    },
    async fetchExtraSettings() {
      try {
        const response = await axios.get(`${API_BASE}/api/tests/extra`)
        this.extraSettings = response.data || {}
      } catch (err) {
        console.error('Fetch extra settings error:', err)
      }
    },
    async fetchDau() {
      try {
        const response = await axios.get(`${API_BASE}/api/dau`)
        this.dauData = response.data || {}
      } catch (err) {
        console.error('Fetch DAU error:', err)
      }
    },
    async updateExtra(key, param, value) {
      try {
        const response = await axios.post(`${API_BASE}/api/tests/extra`, {
          key: key,
          settings: { [param]: value },
        })
        this.extraSettings = response.data || {}
      } catch (err) {
        console.error('Update extra settings error:', err)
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
        if (this.sortDirection === 'asc') {
          this.sortDirection = 'desc'
        } else {
          // Третий клик — возврат к умной сортировке
          this.sortField = 'smart'
          this.sortDirection = 'asc'
        }
      } else {
        this.sortField = field
        this.sortDirection = 'asc'
      }
    },
    selectTest(test) {
      this.selectedTest = test
    },
    formatDate(dateStr, distributionType) {
      if (!dateStr) return 'N/A'
      const date = new Date(dateStr)
      const msk = new Date(date.toLocaleString('en-US', { timeZone: 'Europe/Moscow' }))
      const day = String(msk.getDate()).padStart(2, '0')
      const month = String(msk.getMonth() + 1).padStart(2, '0')
      const year = msk.getFullYear()
      let result = `${day}.${month}.${year}`
      if (distributionType === 'SERVER_DYNAMIC') {
        const hours = String(msk.getHours()).padStart(2, '0')
        const minutes = String(msk.getMinutes()).padStart(2, '0')
        result += ` ${hours}:${minutes}`
      }
      return result
    },
    formatPlatform(name) {
      if (!name) return ''
      return name.toUpperCase() === 'DROID' ? 'ANDROID' : name
    },
    platformIcon(name) {
      const n = (name || '').toUpperCase()
      if (n === 'IOS') {
        return '<svg width="18" height="18" viewBox="0 0 24 24" fill="#3b82f6"><path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.8-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M13 3.5c.73-.83 1.94-1.46 2.94-1.5.13 1.17-.34 2.35-1.04 3.19-.69.85-1.83 1.51-2.95 1.42-.15-1.15.41-2.35 1.05-3.11z"/></svg>'
      }
      if (n === 'DROID' || n === 'ANDROID') {
        return '<svg width="18" height="18" viewBox="0 0 24 24" fill="#22c55e"><path d="M6 18c0 .55.45 1 1 1h1v3.5c0 .83.67 1.5 1.5 1.5s1.5-.67 1.5-1.5V19h2v3.5c0 .83.67 1.5 1.5 1.5s1.5-.67 1.5-1.5V19h1c.55 0 1-.45 1-1V8H6v10zM3.5 8C2.67 8 2 8.67 2 9.5v7c0 .83.67 1.5 1.5 1.5S5 17.33 5 16.5v-7C5 8.67 4.33 8 3.5 8zm17 0c-.83 0-1.5.67-1.5 1.5v7c0 .83.67 1.5 1.5 1.5s1.5-.67 1.5-1.5v-7c0-.83-.67-1.5-1.5-1.5zm-4.97-5.84l1.3-1.3c.2-.2.2-.51 0-.71-.2-.2-.51-.2-.71 0l-1.48 1.48A5.84 5.84 0 0012 1c-.96 0-1.86.23-2.66.63L7.85.15c-.2-.2-.51-.2-.71 0-.2.2-.2.51 0 .71l1.31 1.31A5.983 5.983 0 006 7h12c0-2.12-1.1-3.98-2.77-5.04zm-3.53.34a1 1 0 110-2 1 1 0 010 2zm5 0a1 1 0 110-2 1 1 0 010 2z"/></svg>'
      }
      return name || ''
    },
    copyToClipboard(text) {
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text)
      } else {
        const textarea = document.createElement('textarea')
        textarea.value = text
        textarea.style.position = 'fixed'
        textarea.style.opacity = '0'
        document.body.appendChild(textarea)
        textarea.select()
        document.execCommand('copy')
        document.body.removeChild(textarea)
      }
    },
    isExpired(test) {
      const endAt = test.end_at
      if (!endAt) return false
      return Date.now() >= new Date(endAt).getTime()
    },
    isOverdueStart(test) {
      if (test.status?.name === 'Запущен') return false
      const startAt = test.start_at
      if (!startAt) return false
      return Date.now() >= new Date(startAt).getTime()
    },
    startingSoon(test) {
      if (test.users_distribution_type !== 'SERVER_DYNAMIC') return false
      const startAt = test.start_at
      if (!startAt) return false
      const diff = new Date(startAt).getTime() - Date.now()
      return diff > 0 && diff <= 24 * 60 * 60 * 1000
    },
    startingSoonText(test) {
      const diff = new Date(test.start_at).getTime() - Date.now()
      if (diff <= 0) return ''
      const totalMinutes = Math.floor(diff / (1000 * 60))
      const hours = Math.floor(totalMinutes / 60)
      const minutes = totalMinutes % 60
      if (hours > 0) return `${hours} ч ${minutes} мин`
      return `${minutes} мин`
    },
    isConfigSent(test) {
      const sentDate = test.dynamic_config?.config_sent_date
      if (!sentDate) return false
      return new Date(sentDate).getTime() < Date.now()
    },
    isRecruiting(test) {
      const startAt = test.recruit?.start_at
      const endAt = test.recruit?.end_at
      if (!startAt) return false
      const now = Date.now()
      const start = new Date(startAt).getTime()
      if (now < start) return false
      if (!endAt) return true
      return now < new Date(endAt).getTime()
    },
    recruitRemaining(test) {
      const endAt = test.recruit?.end_at
      if (!endAt) return ''
      const diff = new Date(endAt).getTime() - Date.now()
      if (diff <= 0) return ''
      const totalHours = Math.floor(diff / (1000 * 60 * 60))
      const days = Math.floor(totalHours / 24)
      const hours = totalHours % 24
      if (days > 0) return `${days} дн ${hours} ч`
      return `${hours} ч`
    },
    testRemaining(test) {
      const endAt = test.end_at
      if (!endAt) return ''
      const diff = new Date(endAt).getTime() - Date.now()
      if (diff <= 0) return ''
      const totalHours = Math.floor(diff / (1000 * 60 * 60))
      const days = Math.floor(totalHours / 24)
      const hours = totalHours % 24
      if (days > 0) return `${days} дн ${hours} ч`
      return `${hours} ч`
    },
    sparklinePath(history, w, h) {
      const values = history.map(p => p.dau)
      const min = Math.min(...values)
      const max = Math.max(...values)
      const range = max - min || 1
      const pad = 2
      const points = values.map((v, i) => {
        const x = (i / (values.length - 1)) * w
        const y = pad + ((max - v) / range) * (h - pad * 2)
        return `${x},${y}`
      })
      return 'M' + points.join('L')
    },
    sparklineArea(history, w, h) {
      const path = this.sparklinePath(history, w, h)
      return `${path}L${w},${h}L0,${h}Z`
    },
    sparklineLastPoint(history, w, h) {
      const values = history.map(p => p.dau)
      const min = Math.min(...values)
      const max = Math.max(...values)
      const range = max - min || 1
      const pad = 2
      const last = values.length - 1
      return {
        x: w,
        y: pad + ((max - values[last]) / range) * (h - pad * 2),
      }
    },
    formatNumber(n) {
      return n.toLocaleString('ru-RU')
    },
    formatDauDate(dateStr, allowRelative = false) {
      if (!dateStr) return ''
      if (allowRelative) {
        const yesterday = new Date()
        yesterday.setDate(yesterday.getDate() - 1)
        const [y, m, d] = dateStr.split('-').map(Number)
        if (yesterday.getFullYear() === y && yesterday.getMonth() + 1 === m && yesterday.getDate() === d) {
          return 'вчера'
        }
      }
      const [y, m, d] = dateStr.split('-')
      return `${d}.${m}.${y}`
    },
    truncate(str, length) {
      if (!str) return ''
      return str.length > length ? str.substring(0, length) + '...' : str
    }
  },
  mounted() {
    this.fetchTests()
    this.fetchAllTests()
    this.fetchExtraSettings()
    this.fetchDau()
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

.test-row.row-running {
  background: #f0fdf4;
}

.test-row.row-running:hover {
  background: #e2f9e8;
}

.test-row.row-recruiting {
  background: #fefce8;
}

.test-row.row-recruiting:hover {
  background: #fef9c3;
}

.test-row.row-expired {
  background: #fff1f2;
}

.test-row.row-expired:hover {
  background: #ffe4e6;
}

.test-key-name code {
  background: #ede9fe;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
  color: #5b21b6;
}

.test-key-name .test-name {
  font-weight: 500;
  color: #1e293b;
  margin-top: 0.35rem;
  font-size: 0.85rem;
}

.status-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 500;
}

.status-platforms {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.platform-icon {
  display: flex;
  align-items: center;
  opacity: 0.7;
}

.platform-icon:hover {
  opacity: 1;
}

.distribution-type {
  font-size: 0.875rem;
  color: #64748b;
}

.dates {
  font-size: 0.8rem;
  color: #64748b;
}

.recruit-hint {
  font-size: 0.7rem;
  color: #a16207;
  margin-top: 0.2rem;
}

.expired-hint {
  font-size: 0.7rem;
  color: #dc2626;
  font-weight: 500;
  margin-top: 0.2rem;
}

.soon-hint {
  font-size: 0.7rem;
  color: #ea580c;
  margin-top: 0.2rem;
}

.soon-hint-ok {
  font-size: 0.7rem;
  color: #16a34a;
  margin-top: 0.2rem;
}

.dau-cell {
  font-size: 0.875rem;
  font-weight: 500;
  color: #334155;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.dau-date {
  font-size: 0.7rem;
  color: #64748b;
  font-weight: 400;
  margin-top: 0.2rem;
}

.dau-na {
  color: #94a3b8;
  font-size: 0.8rem;
}

.dau-cell.has-tooltip {
  position: relative;
  cursor: default;
}

.dau-tooltip {
  display: none;
  position: absolute;
  bottom: calc(100% + 6px);
  left: 50%;
  transform: translateX(-50%);
  background: #1e293b;
  color: #f1f5f9;
  border-radius: 8px;
  padding: 0.65rem 0.85rem;
  font-size: 0.78rem;
  white-space: nowrap;
  z-index: 50;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
  pointer-events: none;
}

.dau-tooltip::after {
  content: '';
  position: absolute;
  top: 100%;
  left: 50%;
  transform: translateX(-50%);
  border: 5px solid transparent;
  border-top-color: #1e293b;
}

.dau-cell.has-tooltip:hover .dau-tooltip {
  display: block;
}

.dau-sparkline {
  width: 100%;
  height: 32px;
  margin-bottom: 0.45rem;
}

.dau-tooltip-header {
  font-weight: 600;
  margin-bottom: 0.4rem;
  padding-bottom: 0.35rem;
  border-bottom: 1px solid #334155;
  color: #94a3b8;
  font-size: 0.72rem;
}

.dau-tooltip-row {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  line-height: 1.6;
}

.dau-tooltip-total {
  font-weight: 600;
  margin-bottom: 0.15rem;
}

.crossable-cell {
  text-align: center;
}

.crossable-checkbox {
  width: 18px;
  height: 18px;
  cursor: pointer;
  accent-color: #667eea;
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

.test-key-link {
  display: inline-block;
  background: #ede9fe;
  padding: 0.4rem 0.75rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-family: monospace;
  color: #5b21b6;
  text-decoration: none;
  transition: all 0.2s ease;
}

.test-key-link:hover {
  background: #ddd6fe;
  color: #4c1d95;
  text-decoration: underline;
}

.groups-compact {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.group-line {
  font-size: 0.875rem;
  color: #1e293b;
  line-height: 1.5;
}

.group-line strong {
  font-weight: 600;
}

.ref-tag {
  color: #047857;
  font-size: 0.8rem;
}

.group-desc {
  color: #64748b;
}

.conflicts-block {
  border-top: 1px solid #f1f5f9;
  padding-top: 1rem;
}

.conflicts-list {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.conflict-row {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.conflict-indicator {
  font-size: 0.85rem;
  flex-shrink: 0;
  width: 1.2em;
  text-align: center;
}

.conflict-indicator.ok {
  color: #059669;
}

.conflict-indicator.missing {
  color: #dc2626;
}

.conflict-indicator.extra {
  color: #d97706;
}

.conflict-key {
  font-family: monospace;
  font-size: 0.8rem;
  color: #5b21b6;
  text-decoration: none;
}

.conflict-key:hover {
  text-decoration: underline;
  color: #4c1d95;
}

.copy-btn {
  cursor: pointer;
  font-size: 0.7rem;
  color: #94a3b8;
  opacity: 0.5;
  transition: opacity 0.15s;
  user-select: none;
}

.copy-btn:hover {
  opacity: 1;
  color: #475569;
}

.no-conflicts {
  color: #059669;
  font-size: 0.875rem;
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
