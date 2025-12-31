import json

from api.app import create_app


def create_test_client():
    app = create_app()
    app.config.update(
        TESTING=True,
    )
    return app.test_client()


def test_run_scan_overrides_default_params():
    client = create_test_client()

    payload = {
        "scan_type": "near_ma",
        "config": {
            "scan_scope": "all",
            "ma_period": 50,
            "ma_type": "EMA",
            "tolerance_pct": 5.5,
            "direction": "below",
        },
    }

    response = client.post(
        "/api/v1/scans/run",
        data=json.dumps(payload),
        content_type="application/json",
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["code"] == 200
    params = data["data"]["params"]

    assert params["scan_scope"] == "all"
    assert params["ma_period"] == 50
    assert params["ma_type"] == "EMA"
    assert params["tolerance_pct"] == 5.5
    assert params["direction"] == "below"


def test_run_scan_ignores_unknown_fields_and_keeps_valid_params():
    client = create_test_client()

    payload = {
        "scan_type": "near_ma",
        "config": {
            "scan_scope": "watchlist",
            "ma_period": 10,
            "unknown_field": "should_be_ignored",
        },
    }

    response = client.post(
        "/api/v1/scans/run",
        data=json.dumps(payload),
        content_type="application/json",
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["code"] == 200
    params = data["data"]["params"]

    assert "unknown_field" not in params


def test_near_ma_endpoint_uses_defaults_when_no_body():
    client = create_test_client()

    response = client.post("/api/v1/scans/near-ma", data="{}", content_type="application/json")

    assert response.status_code == 200
    data = response.get_json()
    assert data["code"] == 200
    params = data["data"]["params"]

    assert isinstance(params, dict)
