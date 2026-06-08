"""Парсинг добавлений игроков в PROD из комментариев AB-теста."""

import re

from players_registry import DEFAULT_NAME, load_registry, save_registry, sync_new_players

PROD_ADDITION_PATTERN = re.compile(
    r"Добавление игрока с Game ID '([^']+)' в Группу '([^']+)', Окружение 'PROD'"
)


def parse_prod_additions(comments: list[dict]) -> list[dict]:
    additions = []
    for comment in comments:
        match = PROD_ADDITION_PATTERN.search(comment.get("message", ""))
        if not match:
            continue
        additions.append(
            {
                "game_id": match.group(1),
                "group": match.group(2),
                "created_at": comment["created_at"],
            }
        )
    return additions


def get_named_prod_saves(comments: list[dict]) -> list[dict]:
    """
    Из комментариев извлекает PROD-добавления, синхронизирует game_id с базой.
    Возвращает только записи с известным именем (не unknown).
    """
    additions = parse_prod_additions(comments)
    registry = load_registry()
    game_ids = {row["game_id"] for row in additions}
    if sync_new_players(registry, game_ids):
        save_registry(registry)

    result = []
    for row in additions:
        name = registry.get(row["game_id"], DEFAULT_NAME)
        if name == DEFAULT_NAME:
            continue
        result.append(
            {
                "game_id": row["game_id"],
                "name": name,
                "group": row["group"],
                "created_at": row["created_at"],
            }
        )
    return result
