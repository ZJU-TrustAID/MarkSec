import json

import pytest

from marksec import Watermarker
from test_toolkit_api import engine  # reuse the small offline model fixture


def test_generate_detect_and_save_with_real_engine(engine, tmp_path):
    toolkit = Watermarker(model='offline-unit-test-model', keep_model=True)
    toolkit._engine = engine
    report = toolkit.generate('the proof is private', max_new_tokens=16)
    text = report['variants'][0]['text']
    assert report['attack']['type'] == 'none'
    assert toolkit.detect(text)['variant']['detection'] == report['variants'][0]['detection']
    destination = tmp_path / 'report.json'
    report.save(destination)
    assert json.loads(destination.read_text())['variants'][0]['text'] == text
    toolkit.close()
    assert toolkit._engine is None
    assert engine.model is None


def test_default_releases_after_error(engine):
    toolkit = Watermarker(model='offline-unit-test-model')
    toolkit._engine = engine
    with pytest.raises(ValueError, match='original prompt'):
        toolkit.method = 'UW'
        toolkit.detect('text')
    assert toolkit._engine is None
    assert engine.model is None


def test_marksec_main_dispatches_toolkit_subcommands(monkeypatch):
    import sys
    import marksec.cli as cli_mod
    import marksec.main as main_mod

    called = []
    monkeypatch.setattr(cli_mod, 'main', lambda: called.append(list(sys.argv)))
    monkeypatch.setattr(sys, 'argv', ['marksec', 'generate', '--help'])
    main_mod.main()
    assert called == [['marksec', 'generate', '--help']]
