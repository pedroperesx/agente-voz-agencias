.PHONY: install verify lint test evals console

install:
	python -m pip install -e ".[dev]"

# Definição de pronto. Confira na saída a contagem de testes, não só o código de saída.
verify:
	ruff check .
	ruff format --check .
	lint-imports
	mypy
	pytest -q

lint:
	ruff check --fix . && ruff format .

test:
	pytest -q

# Conversas reais com o modelo. Precisa de chaves reais no .env.
evals:
	pytest -m llm -q

console:
	python -m agente_voz.main console
