"""Speech recognition backends: the same Whisper Large V3 model, on any computer.

  mlx             MLX Whisper (`mlx-whisper`), Apple silicon Macs only: the original Reel Factory backend
  faster-whisper  faster-whisper (CTranslate2), Linux, Windows (WSL2) and Intel Macs: runs on the CPU (int8) or an
                  NVIDIA GPU (float16), with about the same accuracy as the original model

config `transcribe.backend`: "auto" (default: mlx when `mlx_whisper` imports, else faster-whisper), "mlx" or
"faster-whisper". `transcribe.model` names the MLX model, `transcribe.faster_model` the faster-whisper one
("large-v3"), `transcribe.device` ("auto" | "cpu" | "cuda") and `transcribe.compute_type` ("auto" | "int8" |
"float16" ...).

Both return the MLX result shape the rest of the engine reads: {"text", "segments": [{"start", "end", "text",
"words": [{"word", "start", "end", "probability"}]}]}.
"""
from __future__ import annotations

import inspect

BACKENDS = ("mlx", "faster-whisper")
_models = {}


def has_mlx():
    try:
        import mlx_whisper  # noqa: F401
        return True
    except Exception:
        return False


def backend(cfg):
    b = (cfg["transcribe"].get("backend") or "auto").lower()
    if b == "auto":
        return "mlx" if has_mlx() else "faster-whisper"
    if b not in BACKENDS:
        raise SystemExit(f"transcribe.backend {b!r}: auto | mlx | faster-whisper")
    return b


def model_name(cfg, b=None):
    t = cfg["transcribe"]
    return t["model"] if (b or backend(cfg)) == "mlx" else t.get("faster_model", "large-v3")


def describe(cfg):
    b = backend(cfg)
    return f"{b} {model_name(cfg, b)}"


def _faster_model(cfg):
    t = cfg["transcribe"]
    name, device, ctype = t.get("faster_model", "large-v3"), t.get("device", "auto"), t.get("compute_type", "auto")
    key = (name, device, ctype)
    if key not in _models:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise SystemExit("faster-whisper is not installed in this Python: run `uv pip install --python .venv faster-whisper` "
                             "(or set transcribe.backend to mlx on an Apple silicon Mac)")
        if device == "auto":
            try:
                import ctranslate2
                device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            except Exception:
                device = "cpu"
        if ctype == "auto":
            ctype = "float16" if device == "cuda" else "int8"
        _models[key] = WhisperModel(name, device=device, compute_type=ctype)
    return _models[key]


def faster_options(decode):
    """the MLX / openai-whisper decode settings -> the ones faster-whisper's transcribe() accepts (unknown ones dropped)"""
    from faster_whisper import WhisperModel
    ok = set(inspect.signature(WhisperModel.transcribe).parameters)
    out = {}
    for k, v in decode.items():
        if k == "temperature" and isinstance(v, tuple):
            v = list(v)
        if k in ok:
            out[k] = v
    return out


def from_faster(segments, info=None):
    """faster-whisper segments -> the MLX result shape"""
    segs = []
    for s in segments:
        words = [{"word": w.word, "start": float(w.start), "end": float(w.end), "probability": float(w.probability)}
                 for w in (getattr(s, "words", None) or [])]
        segs.append({"start": float(s.start), "end": float(s.end), "text": s.text, "words": words})
    return {"text": "".join(s["text"] for s in segs).strip(), "segments": segs,
            "language": getattr(info, "language", None)}


def transcribe(audio, cfg, language, initial_prompt=None, word_timestamps=True, **decode):
    """audio: a 16 kHz wav path or a float32 numpy array at 16 kHz"""
    b = backend(cfg)
    if b == "mlx":
        try:
            import mlx_whisper
        except ImportError:
            raise SystemExit("mlx_whisper is not installed: `uv pip install --python .venv mlx-whisper` (Apple silicon only), "
                             "or set transcribe.backend to faster-whisper")
        try:
            import mlx.core as mx
            mx.random.seed(0)
        except Exception:
            pass
        return mlx_whisper.transcribe(audio, path_or_hf_repo=cfg["transcribe"]["model"], language=language,
                                      word_timestamps=word_timestamps, initial_prompt=initial_prompt, verbose=False, **decode)
    m = _faster_model(cfg)
    opts = faster_options(dict(decode, language=language, initial_prompt=initial_prompt, word_timestamps=word_timestamps))
    segments, info = m.transcribe(audio, **opts)
    return from_faster(list(segments), info)
