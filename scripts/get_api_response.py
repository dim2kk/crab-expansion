#!/usr/bin/env python3

import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR.parent / "data"
JWT_FILE = DATA_DIR / "jwt.json"
OUTPUT_FILE = SCRIPT_DIR / "api_response.json"
API_URL = "https://crab.local.playrix.com/api/v1/statuses/"

# Загружаем .env из корня проекта
load_dotenv(SCRIPT_DIR.parent / ".env")


def load_token() -> str:
    with open(JWT_FILE) as f:
        data = json.load(f)
    return data["token"]


def refresh_token():
    """Перевыпускает JWT токен"""
    print("Перевыпускаем токен...")
    access_token = os.getenv("ACCESS_TOKEN")
    if not access_token:
        raise RuntimeError("ACCESS_TOKEN не найден в .env файле")
    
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
    
    print("Токен обновлён")


def fetch_projects(token: str) -> requests.Response:
    return requests.get(
        API_URL,
        headers={"X-Auth-Token": token},
    )


def main():
    token = load_token()
    response = fetch_projects(token)

    # Если токен недействителен, перевыпускаем и повторяем запрос
    if response.status_code == 401:
        refresh_token()
        token = load_token()
        response = fetch_projects(token)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(response.json(), f, indent=2, ensure_ascii=False)

    print(f"Результат сохранён в {OUTPUT_FILE.name}")


if __name__ == "__main__":
    main()
