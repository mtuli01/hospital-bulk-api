# Hospital Bulk Processing API

FastAPI service that accepts a CSV of hospitals, creates them in the Hospital Directory API concurrently, and activates the whole batch once done. Jobs run in the background so uploads return immediately with a job ID you can poll.

**Live demo**: https://hospital-bulk-api-wz3m.onrender.com — try `/docs` for the Swagger UI.
*Hosted on Render's free tier; the instance sleeps after 15 min of idle and the first request after that cold-starts in ~30 seconds.*

## Running locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Or with Docker:

```bash
docker compose up --build
```

Once running, the interactive Swagger UI is available at [http://localhost:8000/docs](http://localhost:8000/docs).

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/hospitals/bulk` | Upload CSV, returns `job_id` |
| GET | `/hospitals/bulk/{job_id}` | Poll job status |
| POST | `/hospitals/bulk/{job_id}/resume` | Retry failed hospitals |
| POST | `/hospitals/bulk/validate` | Validate CSV without processing |
| GET | `/health` | Health check |

## CSV format

Required columns: `name`, `address`. Optional: `phone`. Max 20 rows.

```
name,address,phone
General Hospital,123 Main St,555-1234
City Clinic,456 Oak Ave,
```

## Job lifecycle

![Job lifecycle](docs/lifecycle.png)

- `completed` — all hospitals created and batch activated
- `partial` — some hospitals failed; use `/resume` to retry them
- `failed` — all hospitals failed (resume still available)

## Tests

```bash
pytest -v
```

## Config

Override via environment variables or `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `HOSPITAL_API_URL` | `https://hospital-directory.onrender.com` | Upstream API base URL |
| `SEMAPHORE_LIMIT` | `10` | Max concurrent outbound requests |
| `MAX_CSV_ROWS` | `20` | Max hospitals per upload |
