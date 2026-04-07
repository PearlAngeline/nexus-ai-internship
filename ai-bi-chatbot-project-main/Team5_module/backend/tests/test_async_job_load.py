import time
from concurrent.futures import ThreadPoolExecutor

from conftest import register_and_login, upload_file


def test_concurrent_async_job_load(app, client, full_mode_df, write_dataset):
    email = "async-load@example.com"
    password = "12345678"
    register_and_login(client, email=email, password=password)

    csv_path = write_dataset(full_mode_df, "csv", "load_test_full")
    up = upload_file(client, csv_path)
    assert up.status_code == 201
    file_id = up.get_json()["file_id"]

    def submit_one_job():
        local_client = app.test_client()
        login = local_client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200

        resp = local_client.post(
            f"/api/analysis/analyze-async/{file_id}",
            json={"timeout_seconds": 120, "max_retries": 1},
        )
        return resp.status_code, (resp.get_json() or {}).get("job_id")

    submissions = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = [ex.submit(submit_one_job) for _ in range(5)]
        for f in futures:
            submissions.append(f.result())

    assert all(status == 202 for status, _ in submissions)
    job_ids = [jid for _, jid in submissions if jid]
    assert len(job_ids) == 5

    poll_client = app.test_client()
    poll_login = poll_client.post("/api/auth/login", json={"email": email, "password": password})
    assert poll_login.status_code == 200

    final_statuses = {}

    for job_id in job_ids:
        state = "unknown"
        for _ in range(30):
            jr = poll_client.get(f"/api/analysis/jobs/{job_id}")
            assert jr.status_code == 200
            state = (jr.get_json() or {}).get("job", {}).get("status", "unknown")
            if state in {"completed", "failed"}:
                break
            time.sleep(0.2)
        final_statuses[job_id] = state

    assert all(state == "completed" for state in final_statuses.values())
