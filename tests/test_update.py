import json
from pathlib import Path

from fastapi.testclient import TestClient

from marksec.api import app as update_app


def test_update_assets_and_version():
    client = TestClient(update_app.create_app())
    versions = json.loads((Path(__file__).resolve().parents[1] / 'marksec/api/component_version.json').read_text(encoding='utf-8'))
    assert client.get('/health').json()['version'] == versions['marksec']
    assert 'assets/update.js' in client.get('/').text
    assert client.get('/assets/update.js').status_code == 200
    assert client.get('/assets/update.css').status_code == 200


def test_update_request_checks_origin_and_active_work(monkeypatch):
    app = update_app.create_app()
    client = TestClient(app)
    payload = {'install_id': 'test-install-1234'}
    assert client.post('/api/update', json=payload).status_code == 403
    assert client.post('/api/update', json=payload, headers={
        'X-TrustLLM-Update': '1', 'Origin': 'https://example.com',
    }).status_code == 403
    app.state.engine.active_runs = 1
    headers = {"Host": "192.168.1.100:8000", "Origin": "http://192.168.1.100:8000",
               "X-TrustLLM-Update": "1"}
    assert client.post("/api/update", json=payload, headers=headers).status_code == 409
    headers["Origin"] = "http://192.168.1.100:9000"
    assert client.post("/api/update", json=payload, headers=headers).status_code == 403
    assert client.post('/api/update', json=payload, headers={
        'X-TrustLLM-Update': '1', 'Origin': 'http://127.0.0.1:8783',
    }).status_code == 409


def test_update_reports_script_result_without_running_git(monkeypatch):
    monkeypatch.setenv('TRUSTLLM_UPDATE_NO_RESTART', '1')
    client = TestClient(update_app.create_app())
    headers = {'X-TrustLLM-Update': '1'}
    monkeypatch.setattr(update_app, '_run_one_click_update', lambda install_id: {
        'ok': False, 'error': 'WORKTREE_DIRTY', 'message': 'dirty',
    })
    assert client.post('/api/update', json={}, headers=headers).status_code == 409
    monkeypatch.setattr(update_app, '_run_one_click_update', lambda install_id: {
        'ok': True, 'updated': True, 'versions': {'marksec': '1.0.1'},
    })
    response = client.post('/api/update', json={}, headers=headers)
    assert response.status_code == 200
    assert response.json()['restart_required'] is True
