.PHONY: help bootstrap up down dev backend-dev frontend-dev test arch lint format typecheck clean

help:
	@echo "Targets:"
	@echo "  bootstrap     Install uv + node dependencies"
	@echo "  up            Start docker compose services (postgres)"
	@echo "  down          Stop docker compose services"
	@echo "  dev           Run backend + frontend dev servers (parallel)"
	@echo "  backend-dev   Run only backend dev server"
	@echo "  frontend-dev  Run only frontend dev server"
	@echo "  test          Run backend tests + frontend tests"
	@echo "  arch          Run backend architecture tests + import-linter"
	@echo "  lint          Run backend ruff + frontend eslint"
	@echo "  format        Auto-format backend (ruff format) + frontend (prettier)"
	@echo "  typecheck     Run backend mypy + frontend tsc"
	@echo "  clean         Remove caches and build artifacts"

bootstrap:
	@command -v uv >/dev/null 2>&1 || { echo "Install uv first: https://docs.astral.sh/uv/"; exit 1; }
	cd backend && uv sync
	cd frontend && npm install

up:
	docker compose up -d

down:
	docker compose down

backend-dev:
	cd backend && uv run uvicorn naruszenia.app.main:app --reload --host 0.0.0.0 --port 8000

frontend-dev:
	cd frontend && npm run dev

dev:
	@$(MAKE) -j2 backend-dev frontend-dev

test:
	cd backend && uv run pytest
	cd frontend && npm run test -- --run

arch:
	cd backend && uv run pytest -m architecture
	cd backend && uv run lint-imports

lint:
	cd backend && uv run ruff check
	cd frontend && npm run lint

format:
	cd backend && uv run ruff format
	cd frontend && npm run format

typecheck:
	cd backend && uv run mypy --strict src/
	cd frontend && npm run typecheck

clean:
	find . -type d \( -name __pycache__ -o -name .pytest_cache -o -name .mypy_cache -o -name .ruff_cache -o -name node_modules -o -name dist -o -name .vite \) -prune -exec rm -rf {} + 2>/dev/null || true
