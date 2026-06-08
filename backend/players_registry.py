"""Постоянная база уникальных game_id тестовых игроков."""

import csv
from pathlib import Path

DATA_DIR = Path("/data") if Path("/data").exists() else Path(__file__).parent.parent / "data"
REGISTRY_FILE = DATA_DIR / "players_registry.csv"

FIELDS = ["game_id", "name"]
DEFAULT_NAME = "unknown"


def load_registry() -> dict[str, str]:
    if not REGISTRY_FILE.exists():
        return {}

    with open(REGISTRY_FILE, newline="", encoding="utf-8") as f:
        return {row["game_id"]: row["name"] for row in csv.DictReader(f)}


def save_registry(registry: dict[str, str]) -> None:
    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(REGISTRY_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for game_id in sorted(registry):
            writer.writerow({"game_id": game_id, "name": registry[game_id]})


def sync_new_players(registry: dict[str, str], game_ids: set[str]) -> list[str]:
    """Добавляет новые game_id с именем unknown. Существующие имена не перезаписывает."""
    new_ids = []
    for game_id in sorted(game_ids):
        if game_id not in registry:
            registry[game_id] = DEFAULT_NAME
            new_ids.append(game_id)
    return new_ids


def list_registry_entries() -> list[dict[str, str]]:
    """Список записей: сначала с именем, затем unknown (внутри групп — по game_id)."""
    registry = load_registry()
    named: list[dict[str, str]] = []
    unknown: list[dict[str, str]] = []
    for game_id in sorted(registry):
        entry = {"game_id": game_id, "name": registry[game_id]}
        if registry[game_id] == DEFAULT_NAME:
            unknown.append(entry)
        else:
            named.append(entry)
    return named + unknown


def update_player_name(game_id: str, name: str) -> None:
    registry = load_registry()
    if game_id not in registry:
        raise KeyError(game_id)
    registry[game_id] = name.strip()
    save_registry(registry)


def delete_player(game_id: str) -> None:
    registry = load_registry()
    if game_id not in registry:
        raise KeyError(game_id)
    del registry[game_id]
    save_registry(registry)
