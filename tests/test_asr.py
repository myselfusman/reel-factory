"""Speech recognition backends (rf/asr.py): auto selection, the faster-whisper option mapping and result shape."""
from types import SimpleNamespace

import pytest

from rf import asr


def cfg(**t):
    return {"transcribe": {"model": "mlx-community/whisper-large-v3-mlx", "faster_model": "large-v3", **t}}


def test_backend_selection(monkeypatch):
    monkeypatch.setattr(asr, "has_mlx", lambda: False)
    assert asr.backend(cfg(backend="auto")) == "faster-whisper"
    assert asr.model_name(cfg(backend="auto")) == "large-v3"
    monkeypatch.setattr(asr, "has_mlx", lambda: True)
    assert asr.backend(cfg()) == "mlx"
    assert asr.model_name(cfg()).endswith("whisper-large-v3-mlx")
    assert asr.backend(cfg(backend="faster-whisper")) == "faster-whisper"
    with pytest.raises(SystemExit):
        asr.backend(cfg(backend="cloud"))


def test_faster_result_has_the_mlx_shape():
    w = SimpleNamespace(word=" Hello", start=0.1, end=0.4, probability=0.9)
    s = SimpleNamespace(start=0.0, end=1.0, text=" Hello there", words=[w])
    out = asr.from_faster([s], SimpleNamespace(language="en"))
    assert out["text"] == "Hello there" and out["language"] == "en"
    assert out["segments"][0]["words"][0] == {"word": " Hello", "start": 0.1, "end": 0.4, "probability": 0.9}


def test_faster_options_keep_what_faster_whisper_takes():
    pytest.importorskip("faster_whisper")
    o = asr.faster_options({"language": "ur", "temperature": (0.0, 0.2), "condition_on_previous_text": False,
                            "hallucination_silence_threshold": 1.0, "verbose": False, "not_an_option": 1})
    assert o["temperature"] == [0.0, 0.2] and o["language"] == "ur" and o["hallucination_silence_threshold"] == 1.0
    assert "verbose" not in o and "not_an_option" not in o


def test_transcribe_with_faster_whisper_uses_the_cached_model(monkeypatch):
    seen = {}

    class M:
        def transcribe(self, audio, **opts):
            seen.update(opts)
            w = SimpleNamespace(word="ہیلو", start=0.0, end=0.3, probability=0.8)
            return iter([SimpleNamespace(start=0.0, end=0.5, text="ہیلو", words=[w])]), SimpleNamespace(language="ur")
    monkeypatch.setattr(asr, "_faster_model", lambda c: M())
    monkeypatch.setattr(asr, "faster_options", lambda d: d)
    r = asr.transcribe("a.wav", cfg(backend="faster-whisper"), "ur", initial_prompt="اردو", word_timestamps=True)
    assert r["segments"][0]["words"][0]["word"] == "ہیلو"
    assert seen["language"] == "ur" and seen["initial_prompt"] == "اردو" and seen["word_timestamps"] is True
