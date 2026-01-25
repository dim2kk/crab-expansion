# CRAB Expansion - Документация для разработчика

## Обзор

CRAB Expansion — веб-приложение для мониторинга AB-тестов Playrix. Состоит из:
- **Backend** — Python API на FastAPI (порт 8191)
- **Frontend** — Vue.js 3 SPA на Vite (порт 8991)

---

## Структура проекта

```
crab-expansion/
├── .env                          # Переменные окружения (ACCESS_TOKEN)
├── .gitignore
├── docker-compose.yml            # Оркестрация контейнеров
├── Makefile                      # Удобные команды
├── DEVELOPMENT.md                # Эта документация
│
├── backend/                      # Python API
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── main.py                   # Основной модуль FastAPI
│   └── requirements.txt          # Python-зависимости
│
├── frontend/                     # Vue.js приложение
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── package.json              # Node-зависимости
│   ├── vite.config.js            # Конфигурация Vite
│   ├── index.html                # Точка входа HTML
│   ├── public/
│   │   └── vite.svg              # Favicon
│   └── src/
│       ├── main.js               # Инициализация Vue
│       └── App.vue               # Главный компонент
│
├── data/                         # Runtime-данные (НЕ в git!)
│   └── jwt.json                  # JWT токен для API CRAB
│
└── scripts/                      # Вспомогательные скрипты и данные
    ├── api_response_statuses.json   # Справочник статусов
    ├── api_response1.json           # Пример ответа API (для справки)
    └── get_api_response.py          # Standalone скрипт для CLI
```

---

## Быстрый старт

### Требования
- Docker & Docker Compose
- Доступ к `crab.local.playrix.com` (VPN)

### Запуск

```bash
# Клонирование (если нужно)
cd /home/ubuntu/crab-expansion

# Создать .env файл с токеном
echo "ACCESS_TOKEN=your-access-token-here" > .env

# Создать директорию data и начальный jwt.json
mkdir -p data
echo '{"token": ""}' > data/jwt.json

# Сборка и запуск
make build
make up

# Или одной командой
docker-compose up -d --build
```

### Доступ
| Сервис | URL |
|--------|-----|
| Frontend | http://localhost:8991 |
| Backend API | http://localhost:8191 |
| Swagger UI | http://localhost:8191/docs |
| ReDoc | http://localhost:8191/redoc |

---

## Makefile команды

```bash
make build     # Собрать Docker-образы
make up        # Запустить контейнеры в фоне
make down      # Остановить контейнеры
make logs      # Показать логи (follow mode)
make restart   # Перезапустить контейнеры
make clean     # Удалить контейнеры и образы
```

---

## Backend API

### Технологии
- Python 3.11
- FastAPI 0.109
- Uvicorn (ASGI-сервер)
- Pydantic (валидация)

### Эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/` | Информация о сервисе |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/statuses` | Список всех статусов AB-тестов |
| `GET` | `/api/abtests` | Список AB-тестов |
| `GET` | `/api/abtests/{id}` | Детали конкретного теста |
| `POST` | `/api/token/refresh` | Обновить JWT токен |

### Параметры `/api/abtests`

| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `filter_active` | bool | `true` | Фильтровать по активным статусам |

### Активные статусы (ALLOWED_STATUS_IDS)

```python
ALLOWED_STATUS_IDS = {85, 1, 8, 11, 15, 52}
# 85 - Черновик
# 1  - Новый
# 8  - Подготовка
# 11 - Запущен
# 15 - Анализ
# 52 - Отправлен в QA
```

### Конфигурация

Переменные окружения:
- `ACCESS_TOKEN` — токен для получения JWT (из `.env`)
- `PYTHONUNBUFFERED=1` — для корректного вывода логов в Docker

Пути внутри контейнера:
- `/app` — код backend (volume: `./backend`)
- `/data` — runtime данные (volume: `./data`)
- `/scripts` — справочники (volume: `./scripts`)

### Hot Reload

Backend запускается с флагом `--reload`, изменения в `./backend/` применяются автоматически.

---

## Frontend

### Технологии
- Vue.js 3.4 (Composition API ready, используется Options API)
- Vite 5 (dev server + bundler)
- Axios (HTTP-клиент)

### Структура App.vue

```
<template>    <!-- UI компонент -->
<script>      <!-- Логика: data, computed, methods, mounted -->
<style>       <!-- Глобальные стили (не scoped) -->
```

### Ключевые computed-свойства

- `availableStatuses` — список статусов для фильтра
- `statusStats` — статистика по статусам для карточек
- `filteredTests` — отфильтрованный и отсортированный список тестов

### API-запросы

```javascript
const API_BASE = import.meta.env.DEV ? 'http://localhost:8191' : ''

// В dev-режиме запросы идут напрямую на backend
// В production — через прокси (настраивается в vite.config.js)
```

### Hot Reload

Vite автоматически обновляет страницу при изменении файлов в `./frontend/src/`.

---

## Docker

### docker-compose.yml

```yaml
services:
  backend:
    ports: "8191:8191"
    volumes:
      - ./backend:/app      # Код
      - ./data:/data        # JWT токен
      - ./scripts:/scripts  # Справочники
    env_file: .env          # ACCESS_TOKEN

  frontend:
    ports: "8991:8991"
    volumes:
      - ./frontend:/app
      - /app/node_modules   # Исключаем node_modules
    depends_on: backend
```

### Сеть

Контейнеры находятся в общей сети `crab-network`. Frontend может обращаться к backend по имени `backend:8191`.

---

## Аутентификация CRAB API

### Схема

```
┌─────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   .env      │───>│  Backend API     │───>│  CRAB API       │
│ ACCESS_TOKEN│    │  refresh_token() │    │  (Playrix)      │
└─────────────┘    └──────────────────┘    └─────────────────┘
                          │
                          v
                   ┌──────────────┐
                   │ data/jwt.json│
                   │   (cached)   │
                   └──────────────┘
```

### Процесс

1. При запросе к `/api/abtests` читается `data/jwt.json`
2. Если токен невалиден (401), вызывается `refresh_token()`
3. `refresh_token()` использует `ACCESS_TOKEN` для получения нового JWT
4. Новый JWT сохраняется в `data/jwt.json`

### Ручное обновление токена

```bash
# Через API
curl -X POST http://localhost:8191/api/token/refresh

# Через CLI-скрипт (требует python-dotenv)
cd scripts && python get_api_response.py
```

---

## Разработка

### Добавление нового эндпоинта

1. Открыть `backend/main.py`
2. Добавить функцию с декоратором:

```python
@app.get("/api/my-endpoint")
async def my_endpoint():
    return {"data": "value"}
```

3. Сохранить — hot reload применит изменения

### Добавление нового Vue-компонента

1. Создать файл в `frontend/src/components/MyComponent.vue`
2. Импортировать в `App.vue`:

```javascript
import MyComponent from './components/MyComponent.vue'
```

3. Зарегистрировать в `components: { MyComponent }`

### Добавление зависимости

**Python:**
```bash
# Добавить в requirements.txt
echo "new-package==1.0.0" >> backend/requirements.txt

# Пересобрать образ
docker-compose build backend
docker-compose up -d backend
```

**Node:**
```bash
# Войти в контейнер
docker exec -it crab-frontend sh

# Установить пакет
npm install new-package

# Или пересобрать образ
docker-compose build frontend
```

---

## Troubleshooting

### Контейнеры не запускаются

```bash
# Проверить логи
docker-compose logs

# Проверить статус
docker-compose ps
```

### Ошибка "JWT файл не найден"

```bash
mkdir -p data
echo '{"token": ""}' > data/jwt.json
docker-compose restart backend
```

### Ошибка "ACCESS_TOKEN не найден"

```bash
# Проверить .env файл
cat .env

# Должно быть:
# ACCESS_TOKEN=your-token-here
```

### Frontend не видит Backend (CORS)

Backend настроен на `allow_origins=["*"]`. Если проблема сохраняется:

```bash
# Проверить, что backend запущен
curl http://localhost:8191/api/health

# Проверить логи frontend
docker-compose logs frontend
```

### Порты заняты

```bash
# Найти процесс на порту
sudo lsof -i :8191
sudo lsof -i :8991

# Или изменить порты в docker-compose.yml
ports:
  - "9191:8191"  # Внешний:Внутренний
```

---

## TODO / Roadmap

- [ ] Добавить фильтрацию по проекту
- [ ] Добавить графики статистики
- [ ] Реализовать WebSocket для real-time обновлений
- [ ] Добавить авторизацию пользователей
- [ ] Написать unit-тесты для backend
- [ ] Добавить E2E тесты (Playwright/Cypress)
- [ ] Production-сборка frontend (nginx)
- [ ] CI/CD pipeline

---

## Контакты

При возникновении вопросов обращайтесь к автору проекта.
