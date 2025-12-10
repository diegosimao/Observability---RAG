.PHONY: up down log build restart

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

build:
	docker compose build

restart: down up

test:
	# Placeholder for tests
	echo "Running tests..."
