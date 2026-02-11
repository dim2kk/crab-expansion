#!/usr/bin/env python3
"""
CRAB Expansion API - Backend сервер для работы с AB-тестами
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Загружаем переменные окружения
# В Docker переменные приходят через env_file, локально из .env в корне
load_dotenv(Path(__file__).parent.parent / ".env")

# Пути к данным
# В Docker: /data и /scripts, локально: ../data и ../scripts
DATA_DIR = Path("/data") if Path("/data").exists() else Path(__file__).parent.parent / "data"
SCRIPTS_DIR = Path("/scripts") if Path("/scripts").exists() else Path(__file__).parent.parent / "scripts"

app = FastAPI(
    title="CRAB Expansion API",
    description="API для работы с AB-тестами Playrix",
    version="1.0.0",
)

# CORS настройки для Vue.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Константы
JWT_FILE = DATA_DIR / "jwt.json"
API_BASE_URL = "https://crab.local.playrix.com/api/v1"
STATUSES_FILE = SCRIPTS_DIR / "api_response_statuses.json"
EXTRA_SETTINGS_FILE = DATA_DIR / "tests_extra_settings.json"

# Разрешённые статусы для фильтрации
ALLOWED_STATUS_IDS = {85, 1, 8, 11, 15, 52}


class StatusInfo(BaseModel):
    """Модель статуса AB-теста"""
    status_id: int
    name: str
    short_name: str
    text_color: str
    background_color: str


class ABTestItem(BaseModel):
    """Модель элемента AB-теста"""
    abtest_id: int
    abtest_key: str
    name: str
    short_name: Optional[str] = None
    status: StatusInfo
    users_distribution_type: Optional[str] = None
    project: Optional[dict] = None
    platforms: Optional[list] = None
    start_at: Optional[str] = None
    end_at: Optional[str] = None
    desc: Optional[str] = None


def load_token() -> str:
    """Загружает JWT токен из файла"""
    try:
        with open(JWT_FILE) as f:
            data = json.load(f)
        return data.get("token", "")
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="JWT файл не найден. Запустите обновление токена.")


def refresh_token():
    """Перевыпускает JWT токен"""
    access_token = os.getenv("ACCESS_TOKEN")
    if not access_token:
        raise HTTPException(status_code=500, detail="ACCESS_TOKEN не найден в .env файле")
    
    response = requests.post(
        "https://atf01.playrix.com/auth/s2s",
        json={
            "service_id": "itbi-prod-crab-76df3e3b9e3a44f7baf89d96e2450a1d",
            "access_token": access_token,
            "scope": ["https://crab.playrix.com/api/auth/scope/"],
        },
    )
    
    with open(JWT_FILE, "w") as f:
        json.dump(response.json(), f, indent=2)
    
    return response.json()


def fetch_abtests(token: str) -> requests.Response:
    """Запрашивает список AB-тестов"""
    return requests.get(
        f"{API_BASE_URL}/abtests/",
        headers={"X-Auth-Token": token},
    )


def load_statuses() -> dict:
    """Загружает статусы из локального файла"""
    try:
        with open(STATUSES_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"data": {"items": []}}


@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {
        "service": "CRAB Expansion API",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/api/health")
async def health_check():
    """Проверка здоровья сервиса"""
    return {"status": "healthy"}


@app.get("/api/statuses")
async def get_statuses():
    """Получить список всех статусов"""
    data = load_statuses()
    return data


@app.get("/api/abtests")
async def get_abtests(filter_active: bool = True):
    """
    Получить список AB-тестов
    
    - filter_active: если True, фильтрует только активные тесты по ALLOWED_STATUS_IDS
    """
    try:
        token = load_token()
        response = fetch_abtests(token)
        
        # Если токен недействителен, перевыпускаем
        if response.status_code == 401:
            refresh_token()
            token = load_token()
            response = fetch_abtests(token)
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Ошибка API CRAB")
        
        data = response.json()
        items = data.get("data", {}).get("items", [])
        
        if filter_active:
            items = [
                item for item in items
                if item.get("status", {}).get("status_id") in ALLOWED_STATUS_IDS
            ]
        
        # Добавляем информацию о статусах
        statuses_data = load_statuses()
        statuses_map = {
            s["status_id"]: s 
            for s in statuses_data.get("data", {}).get("items", [])
        }
        
        return {
            "total": len(items),
            "items": items,
            "statuses": statuses_map,
            "allowed_status_ids": list(ALLOWED_STATUS_IDS),
        }
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Ошибка соединения: {str(e)}")


@app.post("/api/token/refresh")
async def api_refresh_token():
    """Перевыпустить JWT токен"""
    try:
        result = refresh_token()
        return {"status": "success", "message": "Токен успешно обновлён"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/abtests/{abtest_id}")
async def get_abtest_detail(abtest_id: int):
    """Получить детали конкретного AB-теста"""
    try:
        token = load_token()
        response = requests.get(
            f"{API_BASE_URL}/abtests/{abtest_id}/",
            headers={"X-Auth-Token": token},
        )
        
        if response.status_code == 401:
            refresh_token()
            token = load_token()
            response = requests.get(
                f"{API_BASE_URL}/abtests/{abtest_id}/",
                headers={"X-Auth-Token": token},
            )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="AB-тест не найден")
        
        return response.json()
        
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Ошибка соединения: {str(e)}")


def load_extra_settings() -> dict:
    """Загружает дополнительные настройки тестов"""
    try:
        with open(EXTRA_SETTINGS_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_extra_settings(settings: dict):
    """Сохраняет дополнительные настройки тестов"""
    with open(EXTRA_SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)


class ExtraSettingsUpdate(BaseModel):
    """Модель обновления настроек теста"""
    key: str
    settings: dict


@app.get("/api/tests/extra")
async def get_extra_settings():
    """Получить дополнительные настройки всех тестов"""
    return load_extra_settings()


@app.post("/api/tests/extra")
async def update_extra_settings(update: ExtraSettingsUpdate):
    """Обновить дополнительные настройки для теста"""
    all_settings = load_extra_settings()
    if update.key not in all_settings:
        all_settings[update.key] = {}
    all_settings[update.key].update(update.settings)
    # Удаляем ключ теста, если все настройки сброшены (все значения falsy)
    if not any(all_settings[update.key].values()):
        del all_settings[update.key]
    save_extra_settings(all_settings)
    return all_settings


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8191)
