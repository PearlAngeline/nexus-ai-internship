import pytest

from conftest import register_and_login, upload_file


@pytest.mark.parametrize("fmt", ["csv", "xlsx", "json", "parquet"])
@pytest.mark.parametrize(
    "dataset_kind,expected_mode",
    [
        ("full", "full_analytics"),
        ("exploratory", "exploratory_only"),
    ],
)
def test_mixed_format_upload_matrix(client, full_mode_df, exploratory_mode_df, write_dataset, fmt, dataset_kind, expected_mode):
    register_and_login(client, email=f"matrix_{dataset_kind}_{fmt}@example.com")

    df = full_mode_df if dataset_kind == "full" else exploratory_mode_df
    file_path = write_dataset(df, fmt, f"{dataset_kind}_{fmt}")

    up = upload_file(client, file_path)
    assert up.status_code == 201
    file_id = up.get_json()["file_id"]

    analyze = client.post(f"/api/analysis/analyze/{file_id}")
    assert analyze.status_code == 200
    payload = analyze.get_json()
    assert payload["analysis_mode"] == expected_mode
