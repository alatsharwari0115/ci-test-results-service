from fastapi.testclient import TestClient
import pytest
from main import app
import db

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db,'DB_PATH',str(tmp_path / "test.db"))
    db.init_db()

client = TestClient(app)
VALID = {"test_name": "test_login", "status": "passed", "commit_sha": "abc123", "duration_ms": 120}

def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_root_returns_running_message():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message":"CI test results service is running"}

def test_unknown_path_returns_404():
    response = client.get("/nope")
    assert response.status_code == 404

def test_post_valid_result_returns_201():
    response = client.post("/results", json={
        "test_name": "test_login",
        "status": "passed",
        "commit_sha": "abc123",
        "duration_ms": 120,
    })
    assert response.status_code == 201
    

def test_post_invalid_status_returns_422():
    response = client.post("/results", json={
        "test_name": "test_login",
        "status": "maybe",
        "commit_sha": "abc123",
        "duration_ms": 120,
    })
    assert response.status_code == 422
    error = response.json()['detail']
    assert error[0]['loc'] == ['body','status']

def test_post_missing_commit_sha_returns_422():
    response = client.post("/results", json = {
        "test_name": "test_login",
        "status": "failed",
        "duration_ms": 120,})
    assert response.status_code == 422
    error = response.json()['detail']
    assert error[0]['loc'] == ['body','commit_sha']
    
def test_posted_results_appear_in_the_results_list():
    payload = {"test_name": "test_login","status": "passed","commit_sha": "abc123","duration_ms": 120,}
    post_response = client.post("/results", json = payload)
    assert post_response.status_code == 201

    get_response = client.get("/results")
    assert get_response.status_code == 200
    assert get_response.json() == [payload]

def test_post_results_returns_sequential_ids():
    payload = {"test_name": "test_login","status": "passed","commit_sha": "abc123","duration_ms": 120,}
    first = client.post("/results", json = payload)
    second = client.post("/results", json = payload)
    
    assert first.json() == {'id': 1}
    assert second.json() == {'id': 2}

def test_mixed_results_per_commit_returns_flaky_tests():
    payload1 = {"test_name": "test_login","status": "passed","commit_sha": "abc123","duration_ms": 120,}
    payload2 = {"test_name": "test_login","status": "failed","commit_sha": "abc123","duration_ms": 120,}
    client.post("/results", json = payload1)
    client.post("/results", json = payload2)
    response = client.get("/flaky")

    assert response.status_code == 200
    assert response.json() == [{'test_name': 'test_login', 'commit_sha': 'abc123'}]

def test_flaky_rates_endpoint_returns_rate_per_test():
    def post(name,sha,status):
        response = client.post("/results", json = {"test_name": name,"status": status,"commit_sha": sha,"duration_ms": 120,})
        assert response.status_code == 201
    
    post("test_login","abc123",'passed')
    post("test_login","abc123",'failed')
    post("test_login","def123",'passed')
    post("test_search","def123",'passed')
    post("test_search","def123",'failed')

    response = client.get("/flaky/rates")

    assert response.json() == [{'test_name': 'test_login', 'commits': 2, 'flaky_commits': 1, 'flakiness_rate': 0.5}, {'test_name': 'test_search', 'commits': 1, 'flaky_commits': 1, 'flakiness_rate': 1.0}]

def test_empty_results_list_returns_empty_list():
    response = client.get("/results")
    assert response.status_code == 200
    assert response.json() == []

def test_flaky_on_empty_database_returns_empty_list():
    assert client.get("/flaky").json() == []

def test_flaky_rates_on_empty_database_returns_empty_list():
    assert client.get("/flaky/rates").json() == []

def test_negative_duration_returns_422():
    response = client.post("/results", json={**VALID, "duration_ms": -1})
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['body', 'duration_ms']

def test_empty_test_name_returns_422():
    response = client.post("/results", json={**VALID, "test_name": ''})
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['body', 'test_name']