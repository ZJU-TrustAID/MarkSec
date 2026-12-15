from marksec import model_paths


def test_hub_model_root_shared_by_status_picker_and_load(tmp_path, monkeypatch):
    shared = tmp_path / "shared"
    snapshot = shared / "org" / "model"
    snapshot.mkdir(parents=True)
    for name in ("config.json", "tokenizer_config.json", "tokenizer.json", "model.safetensors"):
        (snapshot / name).write_text('{"fixture":true}')
    monkeypatch.setenv("HF_MODELS_ROOT", str(tmp_path / "fallback"))
    monkeypatch.setenv("TRUSTLLM_MODELS_ROOT", str(shared))
    assert model_paths.snapshot_status("org/model")["path"] == str(snapshot)
    assert model_paths.local_models()[0]["path"] == str(snapshot)
    assert model_paths.resolve_model_path("org/model") == str(snapshot)
    assert not model_paths.snapshot_status("org/model", "other")["local"]
    monkeypatch.delenv("TRUSTLLM_MODELS_ROOT")
    assert model_paths.default_models_root() == tmp_path / "fallback"
