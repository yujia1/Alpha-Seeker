run-api:
	cd backend && uvicorn app.main:app --reload

run-web:
	cd frontend && npm run dev

lint:
	ruff . && black .

test:
	cd backend && pytest -q


