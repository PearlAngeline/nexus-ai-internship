from conftest import register_and_login, upload_file


def test_full_mode_dataset_regression(client, full_mode_df, write_dataset):
    register_and_login(client, email="fullmode@example.com")

    csv_path = write_dataset(full_mode_df, "csv", "full_mode")
    up = upload_file(client, csv_path)
    assert up.status_code == 201

    file_id = up.get_json()["file_id"]

    analyze = client.post(f"/api/analysis/analyze/{file_id}")
    assert analyze.status_code == 200
    payload = analyze.get_json()

    assert payload["analysis_mode"] == "full_analytics"
    snapshot = payload["results"]["business_snapshot"]
    assert set(snapshot.keys()) == {
        "total_revenue",
        "average_order_value",
        "unique_customers",
        "total_orders",
    }

    chat = client.post(
        f"/api/analysis/chat/{file_id}",
        json={"question": "What is my revenue trend this month?", "use_gemini": False},
    )
    assert chat.status_code == 200
    assert chat.get_json().get("success") is True


def test_exploratory_mode_dataset_regression(client, exploratory_mode_df, write_dataset):
    register_and_login(client, email="exploremode@example.com")

    xlsx_path = write_dataset(exploratory_mode_df, "xlsx", "exploratory_mode")
    up = upload_file(client, xlsx_path)
    assert up.status_code == 201

    file_id = up.get_json()["file_id"]

    analyze = client.post(f"/api/analysis/analyze/{file_id}")
    assert analyze.status_code == 200
    payload = analyze.get_json()
    assert payload["analysis_mode"] == "exploratory_only"

    chat = client.post(
        f"/api/analysis/chat/{file_id}",
        json={"question": "Show missing data summary", "use_gemini": False},
    )
    assert chat.status_code == 200
    assert chat.get_json().get("success") is True

    # Ensure previously failing endpoints now degrade gracefully.
    filters = client.get(f"/api/analysis/filter/available-values/{file_id}")
    assert filters.status_code == 200

    txn = client.get(f"/api/analysis/filter/transactions/{file_id}")
    assert txn.status_code == 400
    body = txn.get_json()
    assert body.get("success") is False
    assert "missing_columns" in body
