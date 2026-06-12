.PHONY: help dev stop logs test lint fmt install

BACKEND_DIR := backend
FRONTEND_DIR := frontend

help:
	@echo "DocMind AI — Developer Commands"
	@echo ""
	@echo "  make dev      Start all services (backend + frontend + redis)"
	@echo "  make stop     Stop all services"
	@echo "  make logs     Follow logs from all services"
	@echo "  make test     Run backend tests"
	@echo "  make lint     Run ruff linter"
	@echo "  make fmt      Auto-format code with ruff"
	@echo "  make install  Install backend dependencies"

dev:
	docker-compose up --build

stop:
	docker-compose down

logs:
	docker-compose logs -f

test:
	cd $(BACKEND_DIR) && poetry run pytest tests/ -v --tb=short

lint:
	cd $(BACKEND_DIR) && poetry run ruff check app/ tasks/ tests/

fmt:
	cd $(BACKEND_DIR) && poetry run ruff format app/ tasks/ tests/

install:
	cd $(BACKEND_DIR) && poetry install
	cd $(FRONTEND_DIR) && npm install

eval:
	cd $(BACKEND_DIR) && poetry run python tests/eval/run_ragas.py
