import re


def _fill_route_placeholders(rule: str) -> str:
    token_map = {
        "file_id": "missing_file_id",
        "job_id": "missing_job_id",
        "time_range": "month",
        "format": "csv",
        "export_id": "missing_export",
        "limit": "5",
        "segment_name": "Loyal Customers",
        "status_type": "critical",
        "category": "Unknown",
    }

    def repl(match):
        name = match.group(1)
        return token_map.get(name, "missing")

    return re.sub(r"<(?:[^:>]+:)?([^>]+)>", repl, rule)


def _pick_method(rule_methods):
    if "GET" in rule_methods:
        return "GET"
    if "POST" in rule_methods:
        return "POST"
    return None


def test_standardized_error_schema_across_api_routes(app, client):
    checked_error_responses = 0

    for rule in app.url_map.iter_rules():
        path = str(rule.rule)
        if not path.startswith("/api/"):
            continue

        method = _pick_method(rule.methods)
        if method is None:
            continue

        # Health endpoint is success-only by design.
        if path == "/api/health":
            continue

        # Use invalid IDs/params to intentionally trigger error paths.
        url = _fill_route_placeholders(path)

        if method == "GET":
            resp = client.get(url)
        else:
            if path == "/api/auth/signup":
                resp = client.post(url, json={})
            elif path == "/api/auth/login":
                resp = client.post(url, json={})
            elif path == "/api/analysis/upload":
                resp = client.post(url, data={})
            else:
                resp = client.post(url, json={})

        if resp.status_code < 400:
            # Some endpoints can still return success in demo mode.
            continue

        body = resp.get_json(silent=True)
        assert isinstance(body, dict), f"Non-JSON error response on {path}"
        assert body.get("success") is False, f"Missing success=false on {path}"
        assert isinstance(body.get("message"), str) and body.get("message"), f"Missing message on {path}"
        checked_error_responses += 1

    # Broad verification coverage across route set.
    assert checked_error_responses >= 30
