from app.store import job_store

VALID_CSV = b"name,address,phone\nGeneral Hospital,123 Main St,555-1234\nCity Clinic,456 Oak Ave,\n"
BAD_CSV = b"name,phone\nGeneral Hospital,555-1234\n"
BIG_CSV = ("name,address\n" + "\n".join(f"H{i},{i} St" for i in range(21))).encode()


async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200


async def test_bulk_returns_job_id(client):
    resp = await client.post("/hospitals/bulk", files={"file": ("h.csv", VALID_CSV, "text/csv")})
    assert resp.status_code == 202
    assert "job_id" in resp.json()


async def test_bulk_rejects_bad_columns(client):
    resp = await client.post("/hospitals/bulk", files={"file": ("h.csv", BAD_CSV, "text/csv")})
    assert resp.status_code == 422


async def test_bulk_rejects_oversized_csv(client):
    resp = await client.post("/hospitals/bulk", files={"file": ("h.csv", BIG_CSV, "text/csv")})
    assert resp.status_code == 422


async def test_status_polling(client):
    resp = await client.post("/hospitals/bulk", files={"file": ("h.csv", VALID_CSV, "text/csv")})
    job_id = resp.json()["job_id"]

    status = await client.get(f"/hospitals/bulk/{job_id}")
    assert status.status_code == 200
    assert status.json()["total_hospitals"] == 2


async def test_status_unknown_job(client):
    resp = await client.get("/hospitals/bulk/nonexistent")
    assert resp.status_code == 404


async def test_validate_valid(client):
    resp = await client.post("/hospitals/bulk/validate", files={"file": ("h.csv", VALID_CSV, "text/csv")})
    assert resp.json()["valid"] is True
    assert resp.json()["total_rows"] == 2


async def test_validate_invalid(client):
    resp = await client.post("/hospitals/bulk/validate", files={"file": ("h.csv", BAD_CSV, "text/csv")})
    assert resp.json()["valid"] is False


async def test_resume_completed_job_fails(client):
    resp = await client.post("/hospitals/bulk", files={"file": ("h.csv", VALID_CSV, "text/csv")})
    job_id = resp.json()["job_id"]
    job_store.get(job_id)["status"] = "completed"

    resp = await client.post(f"/hospitals/bulk/{job_id}/resume")
    assert resp.status_code == 400


async def test_resume_partial_job(client):
    resp = await client.post("/hospitals/bulk", files={"file": ("h.csv", VALID_CSV, "text/csv")})
    job_id = resp.json()["job_id"]

    job = job_store.get(job_id)
    job["status"] = "partial"
    job["hospitals"] = [{
        "row": 1, "name": "General Hospital", "address": "123 Main St",
        "phone": None, "hospital_id": None, "status": "failed", "error": "timeout"
    }]
    job["failed_hospitals"] = 1

    resp = await client.post(f"/hospitals/bulk/{job_id}/resume")
    assert resp.status_code == 200
    assert resp.json()["status"] == "processing"
