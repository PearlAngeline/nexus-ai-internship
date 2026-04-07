from conftest import register_and_login, upload_file
from api import analysis_routes


def test_report_payload_includes_complete_date_range(client, full_mode_df, write_dataset):
    email = "report-date-range@example.com"
    register_and_login(client, email=email)

    csv_path = write_dataset(full_mode_df, "csv", "report_date_range_full")
    up = upload_file(client, csv_path)
    assert up.status_code == 201
    file_id = up.get_json()["file_id"]

    analyze = client.post(f"/api/analysis/analyze/{file_id}")
    assert analyze.status_code == 200

    payload = analysis_routes._build_report_payload(email, file_id)
    snapshot = payload.get("business_snapshot", {})
    date_range = snapshot.get("date_range", {})

    assert date_range.get("start") == "2024-01-01"
    assert date_range.get("end") == "2024-02-05"
