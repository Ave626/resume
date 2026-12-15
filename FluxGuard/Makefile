.PHONY: help install dev run prod worker worker-dev migrate makemigrations downgrade test

POETRY := poetry run

help:
	@echo "Available targets:"
	@echo "  install         Install dependencies via Poetry"
	@echo "  dev             Run FastAPI with auto-reload (port 8000)"
	@echo "  prod            Run FastAPI with multiple workers"
	@echo "  worker          Run Taskiq worker (2 processes, 100 async tasks)"
	@echo "  worker-dev      Run Taskiq worker with auto-reload"
	@echo "  migrate         Apply Alembic migrations (upgrade head)"
	@echo "  makemigrations  Create Alembic revision (usage: make makemigrations m=\"message\")"
	@echo "  downgrade       Revert last Alembic migration"
	@echo "  test            Run pytest test suite"

install:
	poetry install

dev:
	$(POETRY) uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run: dev

prod:
	$(POETRY) uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

worker:
	$(POETRY) taskiq worker app.worker:broker -w 2 --max-async-tasks 100

worker-dev:
	$(POETRY) taskiq worker app.worker:broker --reload -w 1

migrate:
	$(POETRY) alembic upgrade head

makemigrations:
ifndef m
	$(error Usage: make makemigrations m="migration message")
endif
	$(POETRY) alembic revision --autogenerate -m "$(m)"

downgrade:
	$(POETRY) alembic downgrade -1

test:
	$(POETRY) pytest
