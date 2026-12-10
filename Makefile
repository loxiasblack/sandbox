.PHONY: clean






clean:
	rm -rf build dist pac-man.spec
	find . -path ./.venv -prune -o -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .mypy_cache	
