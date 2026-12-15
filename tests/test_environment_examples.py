import asyncio
import json
import math

from fastapi.testclient import TestClient
from marksec.api.app import create_app


def test_environment_is_lightweight_and_configuration_reaches_next_worker(monkeypatch, tmp_path):
    async def forbidden(*args, **kwargs):
        raise AssertionError('Configuration must not load a model.')
    monkeypatch.setattr(asyncio, 'create_subprocess_exec', forbidden)
    app = create_app()
    client = TestClient(app)
    assert client.get('/api/env-card').json()['roles'][0]['accepts'] == ['local_path', 'hf']
    model = tmp_path / 'model'; model.mkdir()
    entry = {'source': 'local_path', 'path': str(model)}
    assert not client.post('/api/real/validate', json={'entry': entry}).json()['ok']
    for filename in ('config.json', 'tokenizer_config.json'):
        (model / filename).write_text('{}')
    assert client.post('/api/real/validate', json={'entry': entry}).json()['ok']
    payload = {'env': {'device': 'cpu', 'dtype': 'float32', 'seed': 19}, 'models': {'default': entry}}
    assert client.post('/v1/config', json=payload).json()['effective'] == 'next_run'
    manager = app.state.engine
    assert manager.settings.model_id == str(model)
    assert manager.settings.seed == 19 and manager.settings.local_files_only
    assert not client.get('/health').json()['model_loaded']
    assert client.get('/v1/model/status').json()['device'] == 'cpu'
    payload['models']['default'] = {'source': 'hf', 'repo': 'bad-format'}
    assert client.post('/v1/config', json=payload).status_code == 422
    assert manager.settings.model_id == str(model)


def test_four_bilingual_examples_and_fixed_replay_evidence():
    client = TestClient(create_app())
    import hashlib
    from pathlib import Path
    for language in ('en', 'zh'):
        examples = client.get('/v1/examples', params={'lang': language}).json()
        assert len(examples) == 4
        assert len({item['prompt'] for item in examples}) == 4
        root = Path(__file__).resolve().parents[1] / 'marksec/api/static/content' / language / 'recorded'
        scenes = client.get('/v1/replays', params={'lang': language}).json()
        assert scenes and len(scenes) == len({item['id'] for item in scenes})
        assert {item['language'] for item in scenes} == {language}
        for item in scenes:
            raw = (root / (item['id'] + '.json')).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == item['sha256']
            scene = client.get('/v1/replays/' + item['id'], params={'lang': language}).json()
            assert scene['provenance']['kind'] == 'recorded'
            assert scene['experiment_config']['chapter_params']['attack'] == item['attack']
            for variant in scene['variants']:
                assert ''.join(t['text'] for t in variant['tokens']) == variant['text']
        principles = client.get('/v1/principles', params={'lang': language}).json()
        assert len(principles) == 16
        assert all(p['provenance']['kind'] == 'illustrative' for p in principles)
        assert all(p['attack']['type'] == 'illustrative_edit' for p in principles)
