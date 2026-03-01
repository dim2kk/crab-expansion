# API Endpoints CRAB

## Авторизация

По умолчанию **все endpoints требуют JWT токен** (`X-Auth-Token` header или cookie).

### Использование токена:
```bash
curl -H "X-Auth-Token: <token>" https://crab.local.playrix.com/api/v1/projects/
```

https://crab.local.playrix.com/api/v1/projects/
## API v1 (`/api/v1/`)

### A/B Тесты (`/api/v1/abtests/`)

**CRUD операции:**
| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/abtests/` | `view_abtest` | Список тестов |
| GET | `/abtests/{key}/` | `view_abtest` | Получить тест |

**Управление тестом:**
| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/abtests/{key}/config.json` | `view_abtest` | Конфиг теста |
| GET | `/abtests/{key}/config-status/` | `view_abtest` | Статус отправки |

**Группы prediction:**
| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/abtests/{key}/prediction-group/` | `view_predictiongroup` | Список групп |
| GET | `/abtests/{key}/prediction-group/{id}/` | `view_predictiongroup` | Получить группу |

**Аудитория:**
| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/abtests/{key}/auditory/` | `view_auditory` | Список аудиторий |
| GET | `/abtests/{key}/auditory/{id}/` | `view_auditory` | Получить аудиторию |
| GET | `/abtests/{key}/last-user-auditory/` | `view_auditory` | Последняя аудитория |

**Комментарии:**
| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/abtests/{key}/comments/` | `view_comment` | Список комментариев |
| GET | `/abtests/{key}/comments/{id}/` | `view_comment` | Получить комментарий |

**История:**
| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/abtests/{key}/history/` | `view_history` | История изменений |
| GET | `/abtests/{key}/history/{id}/` | `view_history` | Конкретное изменение |

### Справочники

| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/projects/` | - | Список проектов |
| GET | `/projects/{id}/` | - | Получить проект |
| GET | `/platforms/` | - | Список платформ |
| GET | `/platforms/{id}/` | - | Получить платформу |
| GET | `/metrics/` | - | Список метрик |
| GET | `/metrics/{id}/` | - | Получить метрику |
| GET | `/abtest_types/` | - | Типы тестов |
| GET | `/abtest_types/{id}/` | - | Получить тип |
| GET | `/statuses/` | - | Статусы тестов |
| GET | `/statuses/{id}/` | - | Получить статус |


## API v2 (`/api/v2/`)

### По проектам (`/api/v2/{project}/`)

| Method | Endpoint | Права | Описание |
|--------|----------|-------|----------|
| GET | `/v2/{project}/ui-config/` | - | Конфигурация UI |
| GET | `/v2/{project}/filters/` | `view_abtestsfilter` | Список фильтров |
| GET | `/v2/{project}/filters/{id}/` | `view_abtestsfilter` | Получить фильтр |

---

## Права доступа
### Основные группы:
- `s-crab-admin` - администраторы (полный доступ)
- `s-crab-testing` - тестировщики (QA)
- `s-crab-data-analyst-{project}` - аналитики данных по проекту
- `s-crab-producer-{project}` - продюсеры по проекту

---

## Окружения

| Окружение | URL |
|-----------|-----|
| Production | `https://crab.local.playrix.com/` |
| Stage | `https://itbi-stage-abtests-web.local.playrix.com` |

---

## Примеры запросов

### 1. Получить список тестов определенного проекта

**Запрос:**
```bash
curl -H "X-Auth-Token: $TOKEN" \
  "https://crab.local.playrix.com/api/v1/abtests/?project__short_name=hs"
```

**Параметры:**
- `project__short_name` - короткое имя проекта (hs, gs, ts, gdt и т.д.)
- `status` - фильтр по статусу (опционально)
- `ordering` - сортировка (опционально, например: `-created_at`)
- `page` - номер страницы (опционально)
- `page_size` - размер страницы (опционально, по умолчанию 100)

**Пример с параметрами:**
```bash
curl -H "X-Auth-Token: $TOKEN" \
  "https://crab.local.playrix.com/api/v1/abtests/?project__short_name=hs&status=active&ordering=-created_at&page=1&page_size=50"
```

---

### 2. Получить детали конкретного теста

**Запрос:**
```bash
curl -H "X-Auth-Token: $TOKEN" \
  "https://crab.local.playrix.com/api/v1/abtests/HS_TEST_001/"
```

---

### 3. Получить конфигурацию теста

**Запрос:**
```bash
curl -H "X-Auth-Token: $TOKEN" \
  "https://crab.local.playrix.com/api/v1/abtests/HS_TEST_001/config.json"
```

---

### 4. Получить историю изменений теста

**Запрос:**
```bash
curl -H "X-Auth-Token: $TOKEN" \
  "https://crab.local.playrix.com/api/v1/abtests/HS_TEST_001/history/"
```

---

### 5. Получить список проектов

**Запрос:**
```bash
curl -H "X-Auth-Token: $TOKEN" \
  "https://crab.local.playrix.com/api/v1/projects/"
```

**Структура ответа:**
```json
{
  "count": 10,
  "results": [
    {
      "id": 1,
      "short_name": "hs",
      "name": "Homescapes",
      "description": "Homescapes game"
    },
    {
      "id": 2,
      "short_name": "gs",
      "name": "Gardenscapes",
      "description": "Gardenscapes game"
    }
  ]
}
```

