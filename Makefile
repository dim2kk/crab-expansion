.PHONY: help build up down logs restart clean

help:
	@echo "CRAB Expansion - Команды управления"
	@echo ""
	@echo "  make build    - Собрать Docker образы"
	@echo "  make up       - Запустить контейнеры"
	@echo "  make down     - Остановить контейнеры"
	@echo "  make logs     - Показать логи"
	@echo "  make restart  - Перезапустить контейнеры"
	@echo "  make clean    - Удалить контейнеры и образы"
	@echo ""

build:
	docker-compose build

up:
	docker-compose up -d
	@echo ""
	@echo "✅ Сервисы запущены!"
	@echo "   Frontend: http://localhost:8991"
	@echo "   Backend:  http://localhost:8191"
	@echo ""

down:
	docker-compose down

logs:
	docker-compose logs -f

restart:
	docker-compose restart

clean:
	docker-compose down -v --rmi local
