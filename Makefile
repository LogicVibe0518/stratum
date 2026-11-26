.PHONY: setup sync check lint fmt type test live api web web-dev web-check photo-model notebook notebook-v2 design-sheet frame-sheet copy-eval chat-eval feature-walk

# Git hooks are shared by every worktree of a repo, and pre-commit writes the path of
# THIS checkout's Python into them. Installing from a worktree would point the main
# checkout's hooks at a folder that is deleted with the worktree, breaking every push.
setup:
	uv sync --all-packages
	@if [ "$$(git rev-parse --git-dir)" = "$$(git rev-parse --git-common-dir)" ]; then \
		uv run pre-commit install --install-hooks; \
	else \
		echo "In a worktree: git hooks belong to the main checkout, so they were left alone."; \
	fi

sync:
	uv sync --all-packages --quiet

lint: sync
	uv run ruff check .
	uv run ruff format --check .

fmt:
	uv run ruff check --fix .
	uv run ruff format .

type: sync
	uv run mypy

test: sync
	uv run pytest

check: lint type test

# Real provider calls that cost real money. Keys come from the environment or .env.
live: sync
	set -a; [ -f .env ] && . ./.env; set +a; STRATUM_LIVE=1 uv run pytest -m live -rs

api: sync
	uv run uvicorn stratum_api.main:app --reload --port 8000

# The real photo model (M17b) on this laptop: about 300 MB into .stratum/models/siglip,
# every file checked against infra/models/siglip.lock.json. Without it (the default) a
# laptop runs with photo search off, as CI does; export the two variables it prints to
# switch it on for `make api` and the worker.
photo-model:
	uv run python infra/models/fetch.py .stratum/models/siglip
	@echo "export STRATUM_SIGLIP_DIR=$$PWD/.stratum/models/siglip STRATUM_SIGLIP_LOCK=$$PWD/infra/models/siglip.lock.json"

# The editor (apps/web, Node 22). `make web` builds it into apps/web/dist, which `make api`
# then serves at http://localhost:8000/app. `make web-dev` is the same editor with instant
# reloads at http://localhost:5173/app, talking to `make api`. Not part of `make check`:
# CI runs `make web-check` as its own job.
web:
	cd apps/web && npm ci --no-audit --no-fund && npm run build

web-dev:
	cd apps/web && npm run dev

web-check:
	cd apps/web && npm ci --no-audit --no-fund && npm run check

# The critic (M12a) is trained by a person, step by step, in this notebook. Opens
# JupyterLab in the browser; jupyter, pandas and matplotlib are fetched for this run
# only and are not project dependencies.
notebook: sync
	uv run --with jupyterlab --with pandas --with matplotlib jupyter lab ml/critic/walkthrough.ipynb

# Critic v2 and the quality bar (M15c), from Taste Lab answers saved as
# ml/critic/labels/taste-lab.jsonl (git-ignored: it holds client posts). Without that
# file the notebook runs on made-up answers and saves nothing.
notebook-v2: sync
	uv run --with jupyterlab --with pandas --with matplotlib jupyter lab ml/critic/walkthrough-v2.ipynb

# Every editing feature once, on fixed posters, in every size, on one sheet (M10i).
# Prints any feature that failed or changed nothing. No keys, no network.
feature-walk: sync
	uv run python -m stratum_worker.edit.walk --out feature-walk.png

# A contact sheet of design-space candidates for one fictional client.
design-sheet: sync
	uv run python -m stratum_worker.design.preview --client kowalski-plumbing --out design-sheet.png

# Before/after framing on a photo you may use: make frame-sheet PHOTO=path/to/photo.jpg
frame-sheet: sync
	@test -n "$(PHOTO)" || (echo "usage: make frame-sheet PHOTO=path/to/photo.jpg" && exit 2)
	uv run python -m stratum_worker.photo.sheet "$(PHOTO)" --out frames.png

# The copy eval (M7b): 30 briefs for the fictional clients, written by the real model,
# scored in code. Costs about a cent. Keys from .env. Report in ml/copy/reports/.
copy-eval: sync
	set -a; [ -f .env ] && . ./.env; set +a; uv run python -m stratum_worker.draft.copyeval $(ARGS)

# The chat eval (M10h): 79 typed changes on fixed posters, read by the real model,
# scored in code. ARGS="--baseline" runs the chat before M10h (prompt v5, no pointing).
chat-eval: sync
	set -a; [ -f .env ] && . ./.env; set +a; uv run python -m stratum_worker.edit.chateval $(ARGS)
