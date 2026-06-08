<template>
  <div class="app">
    <header class="header">
      <div class="header-content">
        <div class="logo">
          <span class="logo-icon">🦀</span>
          <h1>CRAB Expansion</h1>
        </div>
        <div class="header-actions">
          <button @click="openPlayersRegistryEditor" class="btn btn-secondary">
            👤 Редактор реестра игроков
          </button>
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
        <!-- Переключатель видов -->
        <div class="view-switcher">
          <button 
            class="view-tab" 
            :class="{ active: viewMode === 'tests' }"
            @click="switchView('tests')"
          >Общий список тестов</button>
          <button 
            class="view-tab" 
            :class="{ active: viewMode === 'variables' }"
            @click="switchView('variables')"
          >Тесты -> переменные</button>
          <button 
            class="view-tab" 
            :class="{ active: viewMode === 'varToTests' }"
            @click="switchView('varToTests')"
          >Переменные -> тесты</button>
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
        <template v-else>
          <template v-if="viewMode === 'tests'">
            <div class="filters">
              <div class="filter-group filter-group-search">
                <label>Поиск:</label>
                <input
                  v-model="searchQuery"
                  type="text"
                  placeholder="Введите ключ или название теста..."
                  class="search-input"
                />
              </div>
              <div class="filter-group">
                <label class="checkbox-label">
                  <input type="checkbox" v-model="onlyRunning" />
                  Только запущенные тесты
                </label>
              </div>
              <div class="filter-group">
                <label class="checkbox-label">
                  <input type="checkbox" v-model="onlyNonCrossable" />
                  Только непересекаемые
                </label>
              </div>
              <div class="filter-group" v-if="selectedTestKeys.size > 0">
                <button
                  class="btn-selection"
                  :class="{ active: showOnlySelected }"
                  @click="showOnlySelected = !showOnlySelected; syncUrlParams()"
                >
                  Только выбранные ({{ selectedTestKeys.size }})
                </button>
                <button class="btn-selection-clear" @click="clearSelection" title="Сбросить выбор">✕</button>
              </div>
              <div class="filter-group filter-group-export">
                <button class="btn btn-secondary btn-export" @click="exportCurrentViewToCsv" :disabled="filteredTests.length === 0">
                  ⬇ CSV
                </button>
                <span class="export-help has-tooltip">
                  ?
                  <span class="dau-tooltip summary-tooltip export-help-tooltip">
                    Выгрузка в CSV текущего отображения. Только столбиков у которых в заголовке проставлены галочки
                  </span>
                </span>
              </div>
            </div>
            <div class="table-container">
          <table class="tests-table">
            <thead>
              <tr>
                <th class="select-col"></th>
                <th @click="sortBy('abtest_key')" class="sortable">
                  <div class="th-with-export-toggle th-with-export-toggle-multi">
                    <span>Тест</span>
                    <span class="export-col-toggle-group" @click.stop>
                      <label class="export-col-toggle export-col-toggle-inline" title="Выгружать название теста">
                        <input type="checkbox" v-model="exportColumns.testName" />
                        <span>назв.</span>
                      </label>
                      <label class="export-col-toggle export-col-toggle-inline" title="Выгружать идентификатор теста">
                        <input type="checkbox" v-model="exportColumns.testId" />
                        <span>id</span>
                      </label>
                    </span>
                  </div>
                  <span v-if="sortField === 'abtest_key'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th>
                  <div class="th-with-export-toggle">
                    <span>Статус</span>
                    <label class="export-col-toggle" title="Включить колонку в CSV">
                      <input type="checkbox" v-model="exportColumns.status" @click.stop />
                    </label>
                  </div>
                </th>
                <th @click="sortBy('users_distribution_type')" class="sortable">
                  <div class="th-with-export-toggle">
                    <span>Тип распределения</span>
                    <label class="export-col-toggle" title="Включить колонку в CSV">
                      <input type="checkbox" v-model="exportColumns.distributionType" @click.stop />
                    </label>
                  </div>
                  <span v-if="sortField === 'users_distribution_type'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th @click="sortBy('start_at')" class="sortable">
                  <div class="th-with-export-toggle">
                    <span>Дата старта</span>
                    <label class="export-col-toggle" title="Включить колонку в CSV">
                      <input type="checkbox" v-model="exportColumns.startAt" @click.stop />
                    </label>
                  </div>
                  <span v-if="sortField === 'start_at'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th @click="sortBy('end_at')" class="sortable">
                  <div class="th-with-export-toggle">
                    <span>Дата завершения</span>
                    <label class="export-col-toggle" title="Включить колонку в CSV">
                      <input type="checkbox" v-model="exportColumns.endAt" @click.stop />
                    </label>
                  </div>
                  <span v-if="sortField === 'end_at'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th>
                  <div class="th-with-export-toggle">
                    <span>DAU</span>
                    <label class="export-col-toggle" title="Включить колонку в CSV">
                      <input type="checkbox" v-model="exportColumns.dau" @click.stop />
                    </label>
                  </div>
                </th>
                <th>Можно пересекать</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="test in filteredTests" :key="test.abtest_id" class="test-row" :class="{ 'row-expired': isExpired(test) || isOverdueStart(test), 'row-recruiting': !isExpired(test) && !isOverdueStart(test) && test.status?.name === 'Запущен' && isRecruiting(test), 'row-running': !isExpired(test) && !isOverdueStart(test) && test.status?.name === 'Запущен' && !isRecruiting(test) }">
                <td class="select-col">
                  <input 
                    type="checkbox" 
                    :checked="selectedTestKeys.has(test.abtest_key)"
                    @change="toggleTestSelection(test.abtest_key)"
                    class="row-select-checkbox"
                  />
                </td>
                <td class="test-key-name clickable-cell" @click="selectTest(test)">
                  <div class="test-key-row">
                    <code>{{ test.abtest_key }}</code>
                    <span
                      class="copy-btn copy-btn-test-key"
                      :class="{ 'copy-btn-test-key--flash': copiedAbtestKey === test.abtest_key }"
                      title="Скопировать id теста"
                      @click.stop="copyTestIdWithFeedback(test.abtest_key)"
                    >&#x2398;</span>
                    <a
                      v-if="getAsanaLink(test)"
                      :href="getAsanaLink(test)"
                      class="asana-test-link"
                      title="Открыть в Asana"
                      target="_blank"
                      rel="noopener noreferrer"
                      @click.stop
                    >
                      <svg class="asana-test-link__icon" role="img" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path fill="#F06A6A" d="M18.78 12.653c-2.882 0-5.22 2.336-5.22 5.22s2.338 5.22 5.22 5.22 5.22-2.34 5.22-5.22-2.336-5.22-5.22-5.22zm-13.56 0c-2.88 0-5.22 2.337-5.22 5.22s2.338 5.22 5.22 5.22 5.22-2.338 5.22-5.22-2.336-5.22-5.22-5.22zm12-6.525c0 2.883-2.337 5.22-5.22 5.22-2.882 0-5.22-2.337-5.22-5.22 0-2.88 2.338-5.22 5.22-5.22 2.883 0 5.22 2.34 5.22 5.22z"/></svg>
                    </a>
                    <a
                      v-if="test.abtest_key"
                      :href="crabDetailsUrl(test.abtest_key)"
                      class="crab-test-link"
                      title="Открыть в CRAB"
                      target="_blank"
                      rel="noopener noreferrer"
                      @click.stop
                    >
                      <img
                        class="crab-test-link__icon"
                        src="https://crab.playrix.com/favicon.ico"
                        width="18"
                        height="18"
                        alt=""
                        loading="lazy"
                        decoding="async"
                      />
                    </a>
                    <a
                      v-if="getBriefLink(test)"
                      :href="getBriefLink(test)"
                      class="brief-test-link"
                      title="Бриф теста"
                      target="_blank"
                      rel="noopener noreferrer"
                      @click.stop
                    >
                      <svg class="brief-test-link__icon" width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="14 2 14 8 20 8"/><line stroke="currentColor" stroke-width="2" stroke-linecap="round" x1="16" x2="8" y1="13" y2="13"/><line stroke="currentColor" stroke-width="2" stroke-linecap="round" x1="16" x2="8" y1="17" y2="17"/><line stroke="currentColor" stroke-width="2" stroke-linecap="round" x1="10" x2="8" y1="9" y2="9"/></svg>
                    </a>
                  </div>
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
                <td class="crossable-cell">
                  <input 
                    type="checkbox" 
                    :checked="extraSettings[test.abtest_key]?.crossable"
                    @change="updateExtra(test.abtest_key, 'crossable', $event.target.checked)"
                    class="crossable-checkbox"
                  />
                </td>
              </tr>
              <tr v-if="filteredTests.length === 0">
                <td colspan="8" class="no-data">
                  Нет данных для отображения
                </td>
              </tr>
            </tbody>
          </table>
            </div>
          </template>
          <template v-else-if="viewMode === 'variables'">
            <div class="filters">
              <div class="filter-group filter-group-search">
                <label>Поиск:</label>
                <input
                  v-model="searchQuery"
                  type="text"
                  placeholder="Введите ключ или название теста..."
                  class="search-input"
                />
              </div>
              <div class="filter-group">
                <label class="checkbox-label">
                  <input type="checkbox" v-model="onlyRunning" />
                  Только запущенные тесты
                </label>
              </div>
              <div class="filter-group">
                <label class="checkbox-label">
                  <input type="checkbox" v-model="onlyNonCrossable" />
                  Только непересекаемые
                </label>
              </div>
              <div class="filter-group" v-if="selectedTestKeys.size > 0">
                <button
                  class="btn-selection"
                  :class="{ active: showOnlySelected }"
                  @click="showOnlySelected = !showOnlySelected; syncUrlParams()"
                >
                  Только выбранные ({{ selectedTestKeys.size }})
                </button>
                <button class="btn-selection-clear" @click="clearSelection" title="Сбросить выбор">✕</button>
              </div>
            </div>
            <div class="table-container">
          <table class="tests-table">
            <thead>
              <tr>
                <th class="select-col"></th>
                <th @click="sortBy('abtest_key')" class="sortable">
                  Тест
                  <span v-if="sortField === 'abtest_key'">{{ sortDirection === 'asc' ? '↑' : '↓' }}</span>
                </th>
                <th>Статус</th>
                <th>DAU</th>
                <th>DAU тестовых групп</th>
                <th>А/Б-переменные</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="test in filteredTests" :key="test.abtest_id" class="test-row">
                <td class="select-col">
                  <input 
                    type="checkbox" 
                    :checked="selectedTestKeys.has(test.abtest_key)"
                    @change="toggleTestSelection(test.abtest_key)"
                    class="row-select-checkbox"
                  />
                </td>
                <td class="test-key-name clickable-cell" @click="selectTest(test)">
                  <div class="test-key-row">
                    <code>{{ test.abtest_key }}</code>
                    <span
                      class="copy-btn copy-btn-test-key"
                      :class="{ 'copy-btn-test-key--flash': copiedAbtestKey === test.abtest_key }"
                      title="Скопировать id теста"
                      @click.stop="copyTestIdWithFeedback(test.abtest_key)"
                    >&#x2398;</span>
                    <a
                      v-if="getAsanaLink(test)"
                      :href="getAsanaLink(test)"
                      class="asana-test-link"
                      title="Открыть в Asana"
                      target="_blank"
                      rel="noopener noreferrer"
                      @click.stop
                    >
                      <svg class="asana-test-link__icon" role="img" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path fill="#F06A6A" d="M18.78 12.653c-2.882 0-5.22 2.336-5.22 5.22s2.338 5.22 5.22 5.22 5.22-2.34 5.22-5.22-2.336-5.22-5.22-5.22zm-13.56 0c-2.88 0-5.22 2.337-5.22 5.22s2.338 5.22 5.22 5.22 5.22-2.338 5.22-5.22-2.336-5.22-5.22-5.22zm12-6.525c0 2.883-2.337 5.22-5.22 5.22-2.882 0-5.22-2.337-5.22-5.22 0-2.88 2.338-5.22 5.22-5.22 2.883 0 5.22 2.34 5.22 5.22z"/></svg>
                    </a>
                    <a
                      v-if="test.abtest_key"
                      :href="crabDetailsUrl(test.abtest_key)"
                      class="crab-test-link"
                      title="Открыть в CRAB"
                      target="_blank"
                      rel="noopener noreferrer"
                      @click.stop
                    >
                      <img
                        class="crab-test-link__icon"
                        src="https://crab.playrix.com/favicon.ico"
                        width="18"
                        height="18"
                        alt=""
                        loading="lazy"
                        decoding="async"
                      />
                    </a>
                    <a
                      v-if="getBriefLink(test)"
                      :href="getBriefLink(test)"
                      class="brief-test-link"
                      title="Бриф теста"
                      target="_blank"
                      rel="noopener noreferrer"
                      @click.stop
                    >
                      <svg class="brief-test-link__icon" width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="14 2 14 8 20 8"/><line stroke="currentColor" stroke-width="2" stroke-linecap="round" x1="16" x2="8" y1="13" y2="13"/><line stroke="currentColor" stroke-width="2" stroke-linecap="round" x1="16" x2="8" y1="17" y2="17"/><line stroke="currentColor" stroke-width="2" stroke-linecap="round" x1="10" x2="8" y1="9" y2="9"/></svg>
                    </a>
                  </div>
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
                  </div>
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
                <td class="dau-cell">
                  <template v-if="testGroupsDau(test) !== null">
                    <div>{{ formatNumber(testGroupsDau(test)) }}</div>
                  </template>
                  <span v-else class="dau-na">N/A</span>
                </td>
                <td
                  class="ab-vars-cell"
                  :class="{ 'ab-vars-cell--manual': hasManualAbVars(test) }"
                >
                  <template v-if="hasDisplayAbVars(test)">
                    <span
                      v-if="hasManualAbVars(test)"
                      class="ab-vars-manual-badge"
                      title="Переменные заданы вручную и хранятся локально"
                    >edited manually</span>
                    <div v-for="group in test.players_groups" :key="group.players_group_id" class="ab-var-group">
                      <div class="ab-var-group-name">{{ group.name }}</div>
                      <div v-if="Object.keys(getDisplayedGroupParams(test, group)).length > 0" class="ab-var-list">
                        <div v-for="(val, key) in getDisplayedGroupParams(test, group)" :key="key" class="ab-var-item">
                          <span class="ab-var-key">{{ key }}</span> = <span class="ab-var-val">{{ val }}</span>
                        </div>
                      </div>
                      <div v-else class="ab-var-empty">—</div>
                    </div>
                  </template>
                  <span v-else class="dau-na">N/A</span>
                </td>
              </tr>
              <tr v-if="filteredTests.length === 0">
                <td colspan="7" class="no-data">
                  Нет данных для отображения
                </td>
              </tr>
            </tbody>
            <tfoot v-if="filteredTests.length > 0">
              <tr class="summary-row">
                <td colspan="4" class="summary-label">Итого</td>
                <td class="dau-cell summary-value has-tooltip">
                  {{ formatNumber(filteredTestGroupsDauTotal) }}
                  <div class="dau-tooltip summary-tooltip">DAU только тех групп теста, которые не отмечены референтными (контрольными, с дефолтным функционалом). Не учитываются пересечения! Из-за этого DAU может дублироваться между тестами.</div>
                </td>
                <td colspan="2"></td>
              </tr>
            </tfoot>
          </table>
            </div>
          </template>
          <template v-else>
            <div class="filters">
              <div class="filter-group filter-group-search">
                <label>Поиск:</label>
                <input
                  v-model="searchVarToTestsQuery"
                  type="text"
                  placeholder="Имя А/Б-переменной..."
                  class="search-input"
                />
              </div>
              <div class="filter-group" v-if="selectedAbVarValueKeys.size > 0">
                <button
                  class="btn-selection"
                  :class="{ active: showOnlySelectedAbVars }"
                  @click="showOnlySelectedAbVars = !showOnlySelectedAbVars; syncUrlParams()"
                >
                  Только выбранные ({{ selectedAbVarValueKeys.size }})
                </button>
                <button class="btn-selection-clear" @click="clearAbVarValueSelection" title="Сбросить выбор">✕</button>
              </div>
            </div>
            <div class="table-container">
          <table class="tests-table">
            <thead>
              <tr>
                <th class="select-col"></th>
                <th>Значение переменной</th>
                <th>Тест</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in displayedVarToTestsRows" :key="row.rowKey" class="test-row">
                <td class="select-col">
                  <input 
                    type="checkbox" 
                    :checked="selectedAbVarValueKeys.has(row.rowKey)"
                    @change="toggleAbVarValueSelection(row.rowKey)"
                    class="row-select-checkbox"
                  />
                </td>
                <td><code class="ab-var-to-tests-val">{{ row.varName }} = {{ row.valueDisplay }}</code></td>
                <td class="var-to-tests-test-col">
                  <div
                    v-for="u in row.usages"
                    :key="u.testKey + '::' + u.groupName"
                    class="var-to-tests-test-line clickable-cell"
                    @click="selectTestByKey(u.testKey)"
                  >
                    <div class="var-to-tests-test-line-row">
                      <code>{{ u.testKey }} ({{ u.groupName }})</code>
                      <span
                        class="copy-btn copy-btn-test-key"
                        :class="{ 'copy-btn-test-key--flash': copiedAbtestKey === row.rowKey + '::' + u.testKey + '::' + u.groupName }"
                        title="Скопировать id теста"
                        @click.stop="copyTestIdWithFeedback(u.testKey, row.rowKey + '::' + u.testKey + '::' + u.groupName)"
                      >&#x2398;</span>
                    </div>
                  </div>
                </td>
              </tr>
              <tr v-if="displayedVarToTestsRows.length === 0">
                <td colspan="3" class="no-data">
                  Нет данных для отображения
                </td>
              </tr>
            </tbody>
          </table>
            </div>
          </template>
        </template>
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
                <div class="detail-item full-width manual-vars-block" v-if="canEditManualAbVars(selectedTest)">
                  <label>А/Б-переменные (редактирование):</label>
                  <p class="manual-vars-help">
                    Для каждой группы — JSON-объект в формате params, допустимо пустое значение {}
                  </p>
                  <div class="manual-vars-grid">
                    <div v-for="group in selectedTest.players_groups" :key="'manual-' + group.players_group_id" class="manual-var-editor">
                      <div class="manual-var-title-row">
                        <div class="manual-var-title">
                          {{ group.name }}
                          <span v-if="group.is_referent" class="ref-tag"> (реф)</span>
                        </div>
                        <button
                          type="button"
                          class="manual-var-reset"
                          @click="resetManualAbVarsGroup(selectedTest, group)"
                        >reset</button>
                      </div>
                      <textarea
                        v-model="manualAbVarsDraft[group.players_group_id]"
                        class="manual-var-input"
                        spellcheck="false"
                        rows="4"
                        placeholder="{}"
                      ></textarea>
                      <div v-if="manualAbVarsErrors[String(group.players_group_id)]" class="manual-var-error">
                        {{ manualAbVarsErrors[String(group.players_group_id)] }}
                      </div>
                    </div>
                  </div>
                  <div class="manual-vars-actions">
                    <button class="btn btn-secondary" @click="initManualAbVarsEditor(selectedTest)" :disabled="manualAbVarsSaving">
                      Сбросить
                    </button>
                    <button class="btn btn-primary" @click="saveManualAbVars" :disabled="manualAbVarsSaving">
                      {{ manualAbVarsSaving ? 'Сохранение...' : 'Сохранить' }}
                    </button>
                  </div>
                  <div v-if="manualAbVarsFormError" class="manual-vars-form-error">{{ manualAbVarsFormError }}</div>
                </div>
                <div class="detail-item full-width conflicts-block">
                  <label class="conflicts-label">Не пересекать с тестами:
                    <span
                      v-if="conflictingTests.length"
                      class="copy-btn copy-btn-test-key"
                      :class="{ 'copy-btn-test-key--flash': copiedAbtestKey === '__conflicts_bl_all__' }"
                      title="Скопировать все id"
                      @click.stop="copyAllConflictKeys"
                    >&#x2398;</span>
                  </label>
                  <div v-if="conflictingTests.length" class="conflicts-list">
                    <div v-for="item in conflictingTests" :key="item.key" class="conflict-row">
                      <span
                        class="conflict-indicator has-tooltip"
                        :class="item.status"
                      >
                        <svg v-if="item.status === 'missing_in_config'" class="conflict-indicator__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9v4m0 4h.01M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/></svg>
                        <svg v-else-if="item.status === 'crossable_in_bl'" class="conflict-indicator__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.75 9.75a2.25 2.25 0 0 1 4.5 0c0 1.125-.75 1.875-1.5 2.25-.75.375-1.5 1.125-1.5 2.25M12 17.25h.01"/></svg>
                        <svg v-else-if="item.status === 'extra_in_config'" class="conflict-indicator__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9" stroke-dasharray="3.5 3"/><path d="M9.75 9.75a2.25 2.25 0 0 1 4.5 0c0 1.125-.75 1.875-1.5 2.25-.75.375-1.5 1.125-1.5 2.25M12 17.25h.01"/></svg>
                        <svg v-else class="conflict-indicator__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>
                        <span class="dau-tooltip conflict-tooltip" role="tooltip">{{ item.tooltip }}</span>
                      </span>
                      <a 
                        :href="'https://crab.playrix.com/details/gs/' + item.key" 
                        target="_blank" 
                        class="conflict-key"
                      >{{ item.key }}</a>
                      <span
                        class="copy-btn copy-btn-test-key"
                        :class="{ 'copy-btn-test-key--flash': copiedAbtestKey === item.key }"
                        title="Скопировать id теста"
                        @click.stop="copyTestIdWithFeedback(item.key)"
                      >&#x2398;</span>
                    </div>
                  </div>
                  <span v-else class="no-conflicts">Нет пересечений</span>
                </div>
                <div class="detail-item full-width prod-saves-block">
                  <label>Сохранки, добавленные вручную на prod:</label>
                  <div v-if="prodSavesLoading" class="prod-saves-muted">Загрузка...</div>
                  <div v-else-if="prodSavesError" class="prod-saves-error">{{ prodSavesError }}</div>
                  <div v-else-if="prodSaves.length" class="prod-saves-list">
                    <div
                      v-for="(item, index) in prodSaves"
                      :key="`${item.game_id}-${item.created_at}-${index}`"
                      class="prod-save-line"
                    >
                      {{ item.game_id }} - {{ item.name }} - {{ item.group }} - {{ formatProdSaveDate(item.created_at) }}
                    </div>
                  </div>
                  <span v-else class="prod-saves-muted">Нет сохранок с известными именами</span>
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

    <div v-if="showPlayersRegistryModal" class="modal-overlay" @click.self="closePlayersRegistryEditor">
      <div class="modal registry-modal">
        <div class="modal-header">
          <h2>Редактор реестра игроков</h2>
          <button @click="closePlayersRegistryEditor" class="modal-close">✕</button>
        </div>
        <div class="modal-body">
          <div v-if="playersRegistryLoading" class="registry-loading">Загрузка реестра...</div>
          <div v-else-if="playersRegistryError" class="registry-error">{{ playersRegistryError }}</div>
          <div v-else-if="playersRegistryItems.length === 0" class="registry-empty">
            Реестр пуст. Записи появятся после добавления игроков в PROD через комментарии тестов.
          </div>
          <div v-else class="registry-list">
            <div
              v-for="item in playersRegistryItems"
              :key="item.game_id"
              class="registry-row"
              :class="{ 'registry-row--unknown': item.name === 'unknown' }"
            >
              <code class="registry-game-id">{{ item.game_id }}</code>
              <input
                v-model="playersRegistryDraft[item.game_id]"
                type="text"
                class="registry-name-input"
                :placeholder="item.name === 'unknown' ? 'unknown' : 'Имя игрока'"
              />
              <button
                class="btn btn-secondary btn-sm"
                :disabled="!isRegistryNameDirty(item.game_id) || registryRowSaving === item.game_id"
                @click="saveRegistryName(item.game_id)"
              >
                {{ registryRowSaving === item.game_id ? '...' : 'Сохранить' }}
              </button>
              <button
                class="btn btn-danger btn-sm"
                :disabled="registryRowDeleting === item.game_id"
                @click="deleteRegistryEntry(item.game_id)"
              >
                {{ registryRowDeleting === item.game_id ? '...' : 'Удалить' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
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

function sortTestsInPlace(result, sortField, sortDirection) {
  if (sortField === 'smart') {
    result.sort((a, b) => {
      const groupA = getStatusGroup(a)
      const groupB = getStatusGroup(b)
      if (groupA !== groupB) return groupA - groupB
      const dateA = a.start_at ? new Date(a.start_at).getTime() : 0
      const dateB = b.start_at ? new Date(b.start_at).getTime() : 0
      return dateB - dateA
    })
  } else {
    result.sort((a, b) => {
      let aVal = a[sortField] || ''
      let bVal = b[sortField] || ''
      if (typeof aVal === 'string') aVal = aVal.toLowerCase()
      if (typeof bVal === 'string') bVal = bVal.toLowerCase()
      if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1
      if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1
      return 0
    })
  }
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
      searchVarToTestsQuery: '',
      onlyRunning: false,
      onlyNonCrossable: false,
      sortField: 'smart',
      sortDirection: 'asc',
      selectedTest: null,
      extraSettings: {},
      dauData: {},
      viewMode: 'tests',
      selectedTestKeys: new Set(),
      showOnlySelected: false,
      selectedAbVarValueKeys: new Set(),
      showOnlySelectedAbVars: false,
      pendingSelectedIds: null,
      exportColumns: {
        testName: true,
        testId: true,
        status: true,
        distributionType: true,
        startAt: true,
        endAt: true,
        dau: true,
      },
      manualAbVarsDraft: {},
      manualAbVarsErrors: {},
      manualAbVarsFormError: '',
      manualAbVarsSaving: false,
      copiedAbtestKey: null,
      copiedFeedbackTimer: null,
      prodSaves: [],
      prodSavesLoading: false,
      prodSavesError: null,
      showPlayersRegistryModal: false,
      playersRegistryItems: [],
      playersRegistryDraft: {},
      playersRegistryLoading: false,
      playersRegistryError: null,
      registryRowSaving: null,
      registryRowDeleting: null,
    }
  },
  computed: {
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
    sortedTestsUnfiltered() {
      const result = [...this.tests]
      sortTestsInPlace(result, this.sortField, this.sortDirection)
      return result
    },
    filteredTests() {
      let result = [...this.tests]

      if (this.searchQuery) {
        const query = this.searchQuery.toLowerCase()
        result = result.filter(test =>
          test.abtest_key?.toLowerCase().includes(query) ||
          test.name?.toLowerCase().includes(query) ||
          test.desc?.toLowerCase().includes(query)
        )
      }

      if (this.onlyRunning) {
        const hiddenStatusIds = new Set([1, 85, 8])
        result = result.filter(test => !hiddenStatusIds.has(test.status?.status_id))
      }

      if (this.onlyNonCrossable) {
        result = result.filter(test => !this.extraSettings[test.abtest_key]?.crossable)
      }

      if (this.showOnlySelected && this.selectedTestKeys.size > 0) {
        result = result.filter(test => this.selectedTestKeys.has(test.abtest_key))
      }

      sortTestsInPlace(result, this.sortField, this.sortDirection)
      return result
    },
    varToTestsRows() {
      const map = new Map()
      for (const test of this.sortedTestsUnfiltered) {
        if (!this.hasDisplayAbVars(test) || !test.players_groups?.length) continue
        for (const group of test.players_groups) {
          const params = this.getDisplayedGroupParams(test, group)
          if (!params || typeof params !== 'object') continue
          for (const varName of Object.keys(params).sort((a, b) => a.localeCompare(b, 'ru'))) {
            const rawVal = params[varName]
            const valueDisplay = this.formatAbVarValueForDisplay(rawVal)
            const rowKey = `${varName}\u0000${valueDisplay}`
            if (!map.has(rowKey)) {
              map.set(rowKey, {
                rowKey,
                varName,
                valueDisplay,
                usages: [],
                usageSigs: new Set(),
              })
            }
            const entry = map.get(rowKey)
            const sig = `${test.abtest_key}\u0000${group.name}`
            if (!entry.usageSigs.has(sig)) {
              entry.usageSigs.add(sig)
              entry.usages.push({
                testKey: test.abtest_key,
                groupName: group.name,
              })
            }
          }
        }
      }
      const rows = []
      for (const entry of map.values()) {
        entry.usages.sort((a, b) => {
          const c1 = a.testKey.localeCompare(b.testKey, 'ru', { sensitivity: 'base' })
          if (c1 !== 0) return c1
          return a.groupName.localeCompare(b.groupName, 'ru', { sensitivity: 'base' })
        })
        rows.push({
          rowKey: entry.rowKey,
          varName: entry.varName,
          valueDisplay: entry.valueDisplay,
          usages: entry.usages,
        })
      }
      rows.sort((a, b) => {
        const c1 = a.varName.localeCompare(b.varName, 'ru', { sensitivity: 'base' })
        if (c1 !== 0) return c1
        return String(a.valueDisplay).localeCompare(String(b.valueDisplay), 'ru', { numeric: true })
      })
      return rows
    },
    varToTestsRowsTextFiltered() {
      const q = (this.searchVarToTestsQuery || '').toLowerCase().trim()
      if (!q) return this.varToTestsRows
      return this.varToTestsRows.filter(r => r.varName.toLowerCase().includes(q))
    },
    displayedVarToTestsRows() {
      let rows = this.varToTestsRowsTextFiltered
      if (this.showOnlySelectedAbVars && this.selectedAbVarValueKeys.size > 0) {
        rows = rows.filter(r => this.selectedAbVarValueKeys.has(r.rowKey))
      }
      return rows
    },
    filteredTestGroupsDauTotal() {
      let sum = 0
      for (const test of this.filteredTests) {
        const val = this.testGroupsDau(test)
        if (val !== null) sum += val
      }
      return sum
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
          const tRealEnd = test.dynamic_config?.manually_stopped_at || test.end_at
          const tEnd = tRealEnd ? new Date(tRealEnd).getTime() : null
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
        const isCrossable = !!this.extraSettings[key]?.crossable
        let status = 'ok'              // есть и там, и там
        if (inConfig && isCrossable) {
          status = 'crossable_in_bl'   // в BL, но помечен как пересекаемый в дашборде
        } else if (inCalc && !inConfig) {
          status = 'missing_in_config' // рассчитали, но не указан в конфиге
        } else if (!inCalc && inConfig) {
          status = 'extra_in_config'   // указан в конфиге, но по расчёту не нужен
        }
        result.push({
          key,
          status,
          tooltip: this.buildConflictTooltip(status, key, sel),
        })
      })

      // Сортировка: сначала проблемные, потом ОК
      result.sort((a, b) => {
        const order = { missing_in_config: 0, crossable_in_bl: 1, extra_in_config: 2, ok: 3 }
        return (order[a.status] ?? 9) - (order[b.status] ?? 9)
      })

      return result
    }
  },
  methods: {
    buildConflictTooltip(status, key, sel) {
      if (status === 'ok') {
        return 'Указано в blacklist и совпадает с расчётом пересечения по датам набора'
      }
      if (status === 'missing_in_config') {
        return 'По датам пересечение есть, но тест не указан в blacklist текущего теста — возможно, его нужно добавить в BL'
      }
      if (status === 'crossable_in_bl') {
        return 'Тест отмечен в дашборде как «можно пересекать», но указан в blacklist — возможно, его нужно удалить из списка BL'
      }
      if (status === 'extra_in_config') {
        return this.explainExtraInConfigTooltip(key, sel)
      }
      return ''
    },
    explainExtraInConfigTooltip(key, sel) {
      const recruitStart = sel.recruit?.start_at ? new Date(sel.recruit.start_at).getTime() : null
      const recruitEnd = sel.recruit?.end_at ? new Date(sel.recruit.end_at).getTime() : null

      if (!recruitStart) {
        return 'У текущего теста не указана дата начала набора — пересечения по датам не рассчитывались. Возможно, запись в blacklist лишняя'
      }

      const test = this.allTests.find(t => t.abtest_key === key)
      if (!test) {
        return 'Указано в blacklist, но тест не найден в данных — пересечение по датам проверить нельзя'
      }

      const otherRecruitStart = test.recruit?.start_at ? new Date(test.recruit.start_at).getTime() : null
      const tStart = test.start_at ? new Date(test.start_at).getTime() : null
      const tRealEnd = test.dynamic_config?.manually_stopped_at || test.end_at
      const tEnd = tRealEnd ? new Date(tRealEnd).getTime() : null

      if (!tStart) {
        return 'У теста нет даты старта — пересечение по датам проверить нельзя. Возможно, запись в blacklist лишняя'
      }

      const otherRecruitBegin = otherRecruitStart ?? tStart
      const aEnd = recruitEnd ?? Infinity

      if (recruitEnd && otherRecruitBegin >= recruitEnd) {
        return 'Набор в этот тест стартует после завершения набора в текущий тест. Возможно, его не должно быть в непересечении'
      }

      if (tEnd && tEnd <= recruitStart) {
        return 'Тест завершается до начала набора в текущий тест. Возможно, его не должно быть в непересечении'
      }

      if (tStart >= aEnd) {
        return 'Старт теста не раньше окончания набора в текущий тест (по полному периоду теста). Возможно, запись в blacklist лишняя'
      }

      return 'Указано в blacklist, но периоды набора/теста не пересекаются по расчёту. Возможно, запись лишняя'
    },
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
        return true
      } catch (err) {
        console.error('Update extra settings error:', err)
        this.error = 'Не удалось сохранить локальные настройки теста'
        return false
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
      this.initManualAbVarsEditor(test)
      this.fetchProdSaves(test.abtest_key)
    },
    async fetchProdSaves(abtestKey) {
      this.prodSaves = []
      this.prodSavesLoading = true
      this.prodSavesError = null
      try {
        const response = await axios.get(
          `${API_BASE}/api/abtests/${encodeURIComponent(abtestKey)}/prod-saves`
        )
        this.prodSaves = response.data.items || []
      } catch {
        this.prodSavesError = 'Не удалось загрузить сохранки'
      } finally {
        this.prodSavesLoading = false
      }
    },
    formatProdSaveDate(dateStr) {
      return this.formatCsvDate(dateStr)
    },
    openPlayersRegistryEditor() {
      this.showPlayersRegistryModal = true
      this.loadPlayersRegistry()
    },
    closePlayersRegistryEditor() {
      this.showPlayersRegistryModal = false
      this.playersRegistryError = null
    },
    async loadPlayersRegistry() {
      this.playersRegistryLoading = true
      this.playersRegistryError = null
      try {
        const response = await axios.get(`${API_BASE}/api/players-registry`)
        this.playersRegistryItems = response.data.items || []
        this.playersRegistryDraft = Object.fromEntries(
          this.playersRegistryItems.map(item => [item.game_id, item.name])
        )
      } catch {
        this.playersRegistryError = 'Не удалось загрузить реестр игроков'
        this.playersRegistryItems = []
        this.playersRegistryDraft = {}
      } finally {
        this.playersRegistryLoading = false
      }
    },
    isRegistryNameDirty(gameId) {
      const item = this.playersRegistryItems.find(row => row.game_id === gameId)
      if (!item) return false
      const draft = (this.playersRegistryDraft[gameId] ?? '').trim()
      return draft !== '' && draft !== item.name
    },
    async saveRegistryName(gameId) {
      const name = (this.playersRegistryDraft[gameId] ?? '').trim()
      if (!name) return
      this.registryRowSaving = gameId
      try {
        await axios.put(
          `${API_BASE}/api/players-registry/${encodeURIComponent(gameId)}`,
          { name }
        )
        await this.loadPlayersRegistry()
        if (this.selectedTest) {
          this.fetchProdSaves(this.selectedTest.abtest_key)
        }
      } catch {
        this.playersRegistryError = `Не удалось сохранить имя для ${gameId}`
      } finally {
        this.registryRowSaving = null
      }
    },
    async deleteRegistryEntry(gameId) {
      this.registryRowDeleting = gameId
      try {
        await axios.delete(
          `${API_BASE}/api/players-registry/${encodeURIComponent(gameId)}`
        )
        await this.loadPlayersRegistry()
        if (this.selectedTest) {
          this.fetchProdSaves(this.selectedTest.abtest_key)
        }
      } catch {
        this.playersRegistryError = `Не удалось удалить запись ${gameId}`
      } finally {
        this.registryRowDeleting = null
      }
    },
    selectTestByKey(abtestKey) {
      const test = this.tests.find(t => t.abtest_key === abtestKey)
      if (test) this.selectTest(test)
    },
    formatAbVarValueForDisplay(val) {
      if (val === null || val === undefined) return ''
      if (typeof val === 'object') return JSON.stringify(val)
      return String(val)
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
    formatCsvDate(dateStr) {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      if (isNaN(date.getTime())) return ''
      const msk = new Date(date.toLocaleString('en-US', { timeZone: 'Europe/Moscow' }))
      const day = String(msk.getDate()).padStart(2, '0')
      const month = String(msk.getMonth() + 1).padStart(2, '0')
      const year = msk.getFullYear()
      const hours = String(msk.getHours()).padStart(2, '0')
      const minutes = String(msk.getMinutes()).padStart(2, '0')
      return `${day}.${month}.${year} ${hours}:${minutes}`
    },
    formatTestNameForCsv(test) {
      return (test.name || '').trim()
    },
    formatTestIdForCsv(test) {
      return (test.abtest_key || '').trim()
    },
    formatPlatformForCsv(name) {
      const normalized = (name || '').toUpperCase()
      if (normalized === 'IOS') return 'iOS'
      if (normalized === 'DROID' || normalized === 'ANDROID') return 'Android'
      return name || ''
    },
    formatPlatformsForCsv(test) {
      if (!Array.isArray(test.platforms) || test.platforms.length === 0) return ''
      return test.platforms
        .map(platform => this.formatPlatformForCsv(platform.short_name))
        .filter(Boolean)
        .join(', ')
    },
    csvEscape(value) {
      const str = String(value ?? '')
      if (/[",\n]/.test(str)) {
        return `"${str.replace(/"/g, '""')}"`
      }
      return str
    },
    exportCurrentViewToCsv() {
      const headers = []
      const extractors = []

      if (this.exportColumns.testName) {
        headers.push('НАЗВАНИЕ')
        extractors.push(test => this.formatTestNameForCsv(test))
      }
      if (this.exportColumns.testId) {
        headers.push('ID')
        extractors.push(test => this.formatTestIdForCsv(test))
      }
      if (this.exportColumns.status) {
        headers.push('СТАТУС')
        extractors.push(test => test.status?.short_name || test.status?.name || '')
        headers.push('ПЛАТФОРМА')
        extractors.push(test => this.formatPlatformsForCsv(test))
      }
      if (this.exportColumns.distributionType) {
        headers.push('ТИП РАСПРЕДЕЛЕНИЯ')
        extractors.push(test => test.users_distribution_type || '')
      }
      if (this.exportColumns.startAt) {
        headers.push('ДАТА СТАРТА')
        extractors.push(test => this.formatCsvDate(test.start_at))
      }
      if (this.exportColumns.endAt) {
        headers.push('ДАТА ЗАВЕРШЕНИЯ')
        extractors.push(test => this.formatCsvDate(test.end_at))
      }
      if (this.exportColumns.dau) {
        headers.push('DAU')
        extractors.push(test => this.dauData[test.abtest_key]?.dau ?? '')
      }

      if (headers.length === 0) {
        this.error = 'Выберите хотя бы один столбец для экспорта в CSV'
        return
      }

      const lines = []
      lines.push(headers.map(this.csvEscape).join(','))
      this.filteredTests.forEach(test => {
        const row = extractors.map(extract => this.csvEscape(extract(test)))
        lines.push(row.join(','))
      })

      const csvContent = '\uFEFF' + lines.join('\n')
      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
      const now = new Date()
      const stamp = [
        now.getFullYear(),
        String(now.getMonth() + 1).padStart(2, '0'),
        String(now.getDate()).padStart(2, '0'),
        String(now.getHours()).padStart(2, '0'),
        String(now.getMinutes()).padStart(2, '0'),
      ].join('-')

      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `tests-export-${stamp}.csv`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(link.href)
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
    copyTestIdWithFeedback(text, flashKey = text) {
      this.copyToClipboard(text)
      if (this.copiedFeedbackTimer) {
        clearTimeout(this.copiedFeedbackTimer)
        this.copiedFeedbackTimer = null
      }
      this.copiedAbtestKey = null
      requestAnimationFrame(() => {
        this.copiedAbtestKey = flashKey
        this.copiedFeedbackTimer = setTimeout(() => {
          this.copiedAbtestKey = null
          this.copiedFeedbackTimer = null
        }, 2000)
      })
    },
    copyAllConflictKeys() {
      const text = this.conflictingTests.map(t => t.key).join('\n')
      if (!text) return
      this.copyTestIdWithFeedback(text, '__conflicts_bl_all__')
    },
    getAsanaLink(test) {
      const raw = test?.asana_link
      if (raw == null || typeof raw !== 'string') return ''
      const trimmed = raw.trim()
      if (!trimmed) return ''
      try {
        const u = new URL(trimmed)
        if (u.protocol !== 'https:') return ''
        const host = u.hostname.toLowerCase()
        if (host !== 'asana.com' && !host.endsWith('.asana.com')) return ''
        return trimmed
      } catch {
        return ''
      }
    },
    getBriefLink(test) {
      const raw = test?.brief_link
      if (raw == null || typeof raw !== 'string') return ''
      const trimmed = raw.trim()
      if (!trimmed) return ''
      try {
        const u = new URL(trimmed)
        if (u.protocol !== 'https:') return ''
        if (!u.hostname) return ''
        return trimmed
      } catch {
        return ''
      }
    },
    crabDetailsUrl(abtestKey) {
      const key = String(abtestKey ?? '').trim()
      if (!key) return 'https://crab.playrix.com/'
      return `https://crab.playrix.com/details/gs/${encodeURIComponent(key)}`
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
    hasAbVars(test) {
      if (!test.players_groups?.length) return false
      return test.players_groups.some(g =>
        g.params && typeof g.params === 'object' && Object.keys(g.params).length > 0
      )
    },
    canEditManualAbVars(test) {
      return Boolean(test?.players_groups?.length)
    },
    getApiDefaultParams(group) {
      const p = group?.params
      if (p && typeof p === 'object' && !Array.isArray(p)) {
        return { ...p }
      }
      return {}
    },
    paramsEqual(a, b) {
      if (a === b) return true
      if (a == null || b == null) return a === b
      if (typeof a !== 'object' || typeof b !== 'object') return a === b
      if (Array.isArray(a) || Array.isArray(b)) return JSON.stringify(a) === JSON.stringify(b)
      const ka = Object.keys(a).sort()
      const kb = Object.keys(b).sort()
      if (ka.length !== kb.length) return false
      for (let i = 0; i < ka.length; i++) {
        const k = ka[i]
        if (k !== kb[i]) return false
        if (!this.paramsEqual(a[k], b[k])) return false
      }
      return true
    },
    hasManualAbVars(test) {
      if (!test?.abtest_key) return false
      const manualByGroup = this.extraSettings[test.abtest_key]?.manual_ab_vars
      return Boolean(
        manualByGroup &&
          typeof manualByGroup === 'object' &&
          !Array.isArray(manualByGroup) &&
          Object.keys(manualByGroup).length > 0
      )
    },
    hasDisplayAbVars(test) {
      return this.hasAbVars(test) || this.hasManualAbVars(test)
    },
    getDisplayedGroupParams(test, group) {
      const id = String(group.players_group_id)
      const manualByGroup = this.extraSettings[test.abtest_key]?.manual_ab_vars
      if (
        manualByGroup &&
        typeof manualByGroup === 'object' &&
        !Array.isArray(manualByGroup) &&
        Object.prototype.hasOwnProperty.call(manualByGroup, id)
      ) {
        const manual = manualByGroup[id]
        if (manual && typeof manual === 'object' && !Array.isArray(manual)) {
          return manual
        }
        return {}
      }
      return this.getApiDefaultParams(group)
    },
    initManualAbVarsEditor(test) {
      this.manualAbVarsErrors = {}
      this.manualAbVarsFormError = ''
      if (!this.canEditManualAbVars(test)) {
        this.manualAbVarsDraft = {}
        return
      }
      const manualByGroup = this.extraSettings[test.abtest_key]?.manual_ab_vars || {}
      const draft = {}
      for (const group of test.players_groups) {
        const key = String(group.players_group_id)
        const fromManual = Object.prototype.hasOwnProperty.call(manualByGroup, key)
        const base = fromManual ? manualByGroup[key] : this.getApiDefaultParams(group)
        const normalized = base && typeof base === 'object' && !Array.isArray(base) ? base : {}
        draft[key] = JSON.stringify(normalized, null, 2)
      }
      this.manualAbVarsDraft = draft
    },
    resetManualAbVarsGroup(test, group) {
      if (!test?.players_groups?.length) return
      const key = String(group.players_group_id)
      const def = this.getApiDefaultParams(group)
      this.manualAbVarsDraft = {
        ...this.manualAbVarsDraft,
        [key]: JSON.stringify(def, null, 2),
      }
      const err = { ...this.manualAbVarsErrors }
      delete err[key]
      this.manualAbVarsErrors = err
    },
    async saveManualAbVars() {
      if (!this.selectedTest || !this.canEditManualAbVars(this.selectedTest)) return

      const nextManualAbVars = {}
      const validationErrors = {}

      for (const group of this.selectedTest.players_groups) {
        const key = String(group.players_group_id)
        const raw = (this.manualAbVarsDraft[key] ?? '').trim()
        const rawJson = raw === '' ? '{}' : raw

        try {
          const parsed = JSON.parse(rawJson)
          if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
            validationErrors[key] = 'Нужен JSON-объект (например, {})'
            continue
          }
          nextManualAbVars[key] = parsed
        } catch (err) {
          validationErrors[key] = 'Некорректный JSON'
        }
      }

      this.manualAbVarsErrors = validationErrors
      if (Object.keys(validationErrors).length > 0) {
        this.manualAbVarsFormError = 'Исправьте ошибки JSON перед сохранением'
        return
      }

      let allMatchApi = true
      for (const group of this.selectedTest.players_groups) {
        const key = String(group.players_group_id)
        if (!this.paramsEqual(nextManualAbVars[key], this.getApiDefaultParams(group))) {
          allMatchApi = false
          break
        }
      }

      this.manualAbVarsFormError = ''
      this.manualAbVarsSaving = true
      const payload = allMatchApi ? null : nextManualAbVars
      const saved = await this.updateExtra(this.selectedTest.abtest_key, 'manual_ab_vars', payload)
      this.manualAbVarsSaving = false
      if (saved) {
        this.initManualAbVarsEditor(this.selectedTest)
      }
    },
    testGroupsDau(test) {
      const dau = this.dauData[test.abtest_key]
      if (!dau?.groups || !test.players_groups?.length) return null
      const testGroupNames = new Set(
        test.players_groups
          .filter(g => g.is_referent === false)
          .map(g => g.name)
      )
      let sum = 0
      let found = false
      for (const [name, value] of Object.entries(dau.groups)) {
        if (testGroupNames.has(name)) {
          sum += value
          found = true
        }
      }
      return found ? sum : null
    },
    truncate(str, length) {
      if (!str) return ''
      return str.length > length ? str.substring(0, length) + '...' : str
    },
    toggleTestSelection(abtestKey) {
      if (this.selectedTestKeys.has(abtestKey)) {
        this.selectedTestKeys.delete(abtestKey)
      } else {
        this.selectedTestKeys.add(abtestKey)
      }
      this.selectedTestKeys = new Set(this.selectedTestKeys)
      if (this.selectedTestKeys.size === 0) {
        this.showOnlySelected = false
      }
      this.syncUrlParams()
    },
    clearSelection() {
      this.selectedTestKeys = new Set()
      this.showOnlySelected = false
      this.syncUrlParams()
    },
    toggleAbVarValueSelection(rowKey) {
      if (this.selectedAbVarValueKeys.has(rowKey)) {
        this.selectedAbVarValueKeys.delete(rowKey)
      } else {
        this.selectedAbVarValueKeys.add(rowKey)
      }
      this.selectedAbVarValueKeys = new Set(this.selectedAbVarValueKeys)
      if (this.selectedAbVarValueKeys.size === 0) {
        this.showOnlySelectedAbVars = false
      }
      this.syncUrlParams()
    },
    clearAbVarValueSelection() {
      this.selectedAbVarValueKeys = new Set()
      this.showOnlySelectedAbVars = false
      this.syncUrlParams()
    },
    switchView(mode) {
      this.viewMode = mode
      this.syncUrlParams()
    },
    syncUrlParams() {
      const parts = []
      if (this.viewMode === 'variables') {
        parts.push('view=variables')
      } else if (this.viewMode === 'varToTests') {
        parts.push('view=varToTests')
      }
      if (this.selectedTestKeys.size > 0) {
        const ids = this.tests
          .filter(t => this.selectedTestKeys.has(t.abtest_key))
          .map(t => t.abtest_id)
        parts.push('sel=' + ids.join(','))
      }
      if (this.showOnlySelected && this.selectedTestKeys.size > 0) {
        parts.push('only=1')
      }
      const qs = parts.length ? '?' + parts.join('&') : ''
      window.history.replaceState({}, '', window.location.pathname + qs)
    },
    applyPendingSelection() {
      if (!this.pendingSelectedIds || this.tests.length === 0) return
      const idSet = new Set(this.pendingSelectedIds)
      const keys = this.tests
        .filter(t => idSet.has(t.abtest_id))
        .map(t => t.abtest_key)
      this.selectedTestKeys = new Set(keys)
      this.pendingSelectedIds = null
    }
  },
  beforeUnmount() {
    if (this.copiedFeedbackTimer) clearTimeout(this.copiedFeedbackTimer)
  },
  mounted() {
    const params = new URLSearchParams(window.location.search)
    const view = params.get('view')
    if (view === 'variables') {
      this.viewMode = 'variables'
    } else if (view === 'varToTests') {
      this.viewMode = 'varToTests'
    }
    const selParam = params.get('sel')
    if (selParam) {
      this.pendingSelectedIds = selParam.split(',').map(Number).filter(n => !isNaN(n))
      if (params.get('only') === '1') {
        this.showOnlySelected = true
      }
    }
    this.fetchTests().then(() => this.applyPendingSelection())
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

.btn-sm {
  padding: 0.4rem 0.75rem;
  font-size: 0.8rem;
}

.btn-danger {
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
}

.btn-danger:hover:not(:disabled) {
  background: #fee2e2;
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
  flex-wrap: nowrap;
  gap: 1.5rem;
  align-items: center;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  overflow-x: auto;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex: 0 0 auto;
}

.filter-group-search {
  flex: 1 1 auto;
  min-width: 260px;
}

.filter-group-export {
  margin-left: auto;
}

.btn-export {
  white-space: nowrap;
}

.export-help {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border: 1px solid #cbd5e1;
  border-radius: 9999px;
  color: #64748b;
  font-size: 0.75rem;
  font-weight: 700;
  line-height: 1;
  cursor: help;
  position: relative;
}

.export-help:hover .dau-tooltip {
  display: block;
}

.export-help-tooltip {
  left: auto;
  right: -6px;
  transform: none;
  white-space: normal;
  width: 260px;
  text-transform: none;
  letter-spacing: normal;
  font-weight: 400;
}

.export-help-tooltip::after {
  left: auto;
  right: 10px;
  transform: none;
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
  width: min(300px, 100%);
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

/* Row selection */
.select-col {
  width: 36px;
  min-width: 36px;
  max-width: 36px;
  text-align: center;
  padding-left: 1rem !important;
  padding-right: 0.15rem !important;
}

.row-select-checkbox {
  width: 16px;
  height: 16px;
  cursor: pointer;
  accent-color: #667eea;
}

.btn-selection {
  padding: 0.4rem 0.85rem;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #64748b;
  font-size: 0.8rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  white-space: nowrap;
}

.btn-selection:hover {
  border-color: #667eea;
  color: #667eea;
}

.btn-selection.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  border-color: transparent;
}

.btn-selection-clear {
  background: none;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  color: #94a3b8;
  font-size: 0.85rem;
  cursor: pointer;
  padding: 0.35rem 0.5rem;
  line-height: 1;
  transition: all 0.15s ease;
}

.btn-selection-clear:hover {
  color: #dc2626;
  border-color: #fecaca;
  background: #fef2f2;
}

/* Summary row */
.summary-row {
  background: #f8fafc;
  border-top: 2px solid #e2e8f0;
}

.summary-label {
  text-align: right;
  font-weight: 600;
  font-size: 0.8rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
  padding-right: 1.5rem !important;
}

.summary-value {
  font-weight: 700 !important;
  color: #1e293b !important;
  position: relative;
  cursor: default;
}

.summary-tooltip {
  white-space: normal !important;
  width: 280px;
  line-height: 1.5;
  font-weight: 400 !important;
  font-size: 0.78rem !important;
}

.summary-value:hover .dau-tooltip {
  display: block;
}

/* AB Variables */
.ab-vars-cell {
  position: relative;
  font-size: 0.78rem;
  vertical-align: top;
  padding-top: 0.75rem !important;
}

.ab-vars-cell--manual {
  padding-right: 5.25rem !important;
}

.ab-vars-manual-badge {
  position: absolute;
  top: 0.35rem;
  right: 0.45rem;
  max-width: 5rem;
  text-align: right;
  line-height: 1.15;
  font-size: 0.58rem;
  font-weight: 500;
  color: #cbd5e1;
  letter-spacing: 0.02em;
  user-select: none;
  pointer-events: auto;
  cursor: help;
}

.ab-var-group {
  margin-bottom: 0.5rem;
}

.ab-var-group:last-child {
  margin-bottom: 0;
}

.ab-var-group-name {
  font-weight: 600;
  color: #1e293b;
  margin-bottom: 0.15rem;
}

.ab-var-list {
  padding-left: 0.75rem;
}

.ab-var-item {
  line-height: 1.6;
  color: #475569;
}

.ab-var-key {
  color: #5b21b6;
  font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 0.72rem;
}

.ab-var-val {
  font-weight: 600;
  color: #0f172a;
}

.ab-var-empty {
  padding-left: 0.75rem;
  color: #94a3b8;
}

.var-to-tests-test-col {
  vertical-align: top;
}

.var-to-tests-test-line {
  padding: 0.15em 0;
  line-height: 1.45;
}

.var-to-tests-test-line-row {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
}

.var-to-tests-test-line .copy-btn-test-key {
  position: relative;
  top: -2px;
}

.var-to-tests-test-line + .var-to-tests-test-line {
  margin-top: 0.25em;
}

/* View Switcher */
.view-switcher {
  display: flex;
  margin-bottom: 1.5rem;
  background: #ffffff;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  overflow: hidden;
}

.view-tab {
  flex: 1;
  padding: 0.85rem 1.25rem;
  border: none;
  background: #ffffff;
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
}

.view-tab:first-child {
  border-right: 1px solid #e2e8f0;
}

.view-tab:hover:not(.active) {
  background: #f8fafc;
  color: #475569;
}

.view-tab.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  font-weight: 600;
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
  border-bottom: 2px solid #e2e8f0;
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

.th-with-export-toggle {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.th-with-export-toggle-multi {
  align-items: flex-start;
}

.export-col-toggle {
  display: inline-flex;
  align-items: center;
  cursor: pointer;
}

.export-col-toggle input {
  width: 14px;
  height: 14px;
  accent-color: #667eea;
}

.export-col-toggle-group {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.export-col-toggle-inline {
  gap: 0.2rem;
  font-size: 0.62rem;
  text-transform: none;
  letter-spacing: normal;
  color: #64748b;
}

.test-row {
  transition: background-color 0.2s;
}

.clickable-cell {
  cursor: pointer;
}

.clickable-cell:hover code {
  background: #ddd6fe;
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

.test-key-row {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  max-width: 100%;
}

.test-key-name code {
  background: #ede9fe;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
  color: #5b21b6;
}

.test-key-name .copy-btn-test-key,
.conflicts-label .copy-btn-test-key,
.conflict-row .copy-btn-test-key,
.var-to-tests-test-line .copy-btn-test-key {
  font-size: 1.8rem;
  line-height: 1;
  opacity: 0.92;
  color: #64748b;
  flex-shrink: 0;
  transition: color 0.15s ease, opacity 0.15s ease, transform 0.15s ease;
}

.test-key-name .copy-btn-test-key:hover,
.conflicts-label .copy-btn-test-key:hover,
.conflict-row .copy-btn-test-key:hover,
.var-to-tests-test-line .copy-btn-test-key:hover {
  opacity: 1;
  color: #334155;
}

.test-key-name .copy-btn-test-key--flash,
.conflicts-label .copy-btn-test-key--flash,
.conflict-row .copy-btn-test-key--flash,
.var-to-tests-test-line .copy-btn-test-key--flash {
  animation: copy-test-key-flash 2s ease-out forwards;
}

.test-key-name .asana-test-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-left: 0.1rem;
  line-height: 0;
  opacity: 0.88;
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.test-key-name .asana-test-link:hover {
  opacity: 1;
  transform: scale(1.06);
}

.test-key-name .asana-test-link__icon {
  display: block;
  vertical-align: middle;
}

.test-key-name .crab-test-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-left: 0.1rem;
  line-height: 0;
  opacity: 0.88;
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.test-key-name .crab-test-link:hover {
  opacity: 1;
  transform: scale(1.06);
}

.test-key-name .crab-test-link__icon {
  display: block;
  width: 18px;
  height: 18px;
  vertical-align: middle;
  border-radius: 3px;
}

.test-key-name .brief-test-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-left: 0.1rem;
  line-height: 0;
  color: #64748b;
  opacity: 0.88;
  transition: opacity 0.15s ease, transform 0.15s ease, color 0.15s ease;
}

.test-key-name .brief-test-link:hover {
  opacity: 1;
  color: #334155;
  transform: scale(1.06);
}

.test-key-name .brief-test-link__icon {
  display: block;
  vertical-align: middle;
}

@keyframes copy-test-key-flash {
  0% {
    opacity: 1;
    color: #059669;
    transform: scale(1.14);
    filter: drop-shadow(0 0 3px rgba(16, 185, 129, 0.55));
  }
  30% {
    opacity: 1;
    color: #10b981;
    transform: scale(1.08);
    filter: drop-shadow(0 0 2px rgba(16, 185, 129, 0.35));
  }
  100% {
    opacity: 0.92;
    color: #64748b;
    transform: scale(1);
    filter: none;
  }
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

.manual-vars-block {
  border-top: 1px solid #f1f5f9;
  padding-top: 1rem;
}

.manual-vars-help {
  margin-top: -0.1rem;
  color: #64748b;
  font-size: 0.82rem;
}

.manual-vars-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 0.8rem;
}

.manual-var-editor {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 0.65rem;
}

.manual-var-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.45rem;
}

.manual-var-title {
  font-size: 0.82rem;
  font-weight: 600;
  color: #1e293b;
  margin-bottom: 0;
  flex: 1;
  min-width: 0;
}

.manual-var-reset {
  flex-shrink: 0;
  border: none;
  background: transparent;
  color: #94a3b8;
  font-size: 0.65rem;
  text-transform: lowercase;
  cursor: pointer;
  padding: 0.1rem 0.35rem;
  border-radius: 4px;
  line-height: 1.2;
}

.manual-var-reset:hover {
  color: #64748b;
  background: #e2e8f0;
}

.manual-var-input {
  width: 100%;
  min-height: 96px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 0.75rem;
  line-height: 1.45;
  padding: 0.55rem;
  resize: vertical;
  background: #ffffff;
  color: #0f172a;
}

.manual-var-input:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.manual-var-error {
  margin-top: 0.35rem;
  color: #dc2626;
  font-size: 0.74rem;
}

.manual-vars-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.6rem;
  margin-top: 0.75rem;
}

.manual-vars-form-error {
  margin-top: 0.45rem;
  color: #dc2626;
  font-size: 0.78rem;
}

.conflicts-block {
  border-top: 1px solid #f1f5f9;
  padding-top: 1rem;
  overflow: visible;
}

.prod-saves-block {
  border-top: 1px solid #f1f5f9;
  padding-top: 1rem;
}

.prod-saves-list {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.prod-save-line {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.85rem;
  color: #334155;
}

.prod-saves-muted {
  color: #94a3b8;
  font-size: 0.85rem;
}

.prod-saves-error {
  color: #dc2626;
  font-size: 0.85rem;
}

.registry-modal {
  max-width: 960px;
}

.registry-loading,
.registry-empty {
  color: #64748b;
  font-size: 0.9rem;
}

.registry-error {
  color: #dc2626;
  font-size: 0.9rem;
}

.registry-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.registry-row {
  display: grid;
  grid-template-columns: minmax(220px, 1fr) minmax(180px, 1.2fr) auto auto;
  gap: 0.5rem;
  align-items: center;
  padding: 0.5rem 0;
  border-bottom: 1px solid #f1f5f9;
}

.registry-row--unknown {
  opacity: 0.85;
}

.registry-game-id {
  font-size: 0.8rem;
  color: #334155;
  word-break: break-all;
}

.registry-name-input {
  width: 100%;
  padding: 0.45rem 0.65rem;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 0.875rem;
}

.registry-name-input:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.15);
}

.conflicts-list {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.conflicts-label {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.conflict-row {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  position: relative;
  z-index: 0;
}

.conflict-row:has(.conflict-indicator:hover) {
  z-index: 10;
}

.conflict-indicator {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 1.2em;
  height: 1.2em;
}

.conflict-indicator.has-tooltip {
  position: relative;
  cursor: help;
}

.conflict-tooltip {
  left: 0;
  top: calc(100% + 6px);
  bottom: auto;
  transform: none;
  white-space: normal;
  width: max-content;
  max-width: min(360px, calc(100vw - 3rem));
  line-height: 1.4;
  text-align: left;
  z-index: 200;
}

.conflict-tooltip::after {
  top: 0;
  left: 10px;
  transform: translateY(-100%);
  border: 5px solid transparent;
  border-bottom-color: #1e293b;
  border-top-color: transparent;
}

.conflict-indicator.has-tooltip:hover .conflict-tooltip {
  display: block;
}

.conflict-indicator__icon {
  width: 1.15em;
  height: 1.15em;
  display: block;
}

.conflict-indicator.ok {
  color: #059669;
}

.conflict-indicator.missing_in_config {
  color: #dc2626;
}

.conflict-indicator.extra_in_config {
  color: #d97706;
}

.conflict-indicator.crossable_in_bl {
  color: #ca8a04;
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
  user-select: none;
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
    gap: 0.9rem;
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
