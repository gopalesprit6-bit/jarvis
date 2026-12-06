import os
import time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE, "data")
DEFAULT_PATH = os.path.join(DATA_DIR, "voiceprint.npz")
MODEL_DIR = os.path.join(DATA_DIR, "voiceprint-model")
THRESHOLD = 0.5

_classifier = [None]
_load_error = [None]


def _get_classifier():
    if _classifier[0] is not None:
        return _classifier[0]
    if _load_error[0] is not None:
        raise RuntimeError(_load_error[0])
    try:
        from speechbrain.inference import SpeakerRecognition
        _classifier[0] = SpeakerRecognition.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            savedir=MODEL_DIR,
        )
    except Exception as e:
        _load_error[0] = type(e).__name__ + " " + str(e)[:300]
        raise RuntimeError(_load_error[0])
    return _classifier[0]


def _to_float(audio):
    a = np.asarray(audio)
    if a.dtype == np.int16:
        return (a.astype(np.float32) / 32768.0).reshape(-1)
    return a.astype(np.float32).reshape(-1)


def _trim_silence(audio, frame=1600, thresh=0.005):
    if audio.size == 0:
        return audio
    n = audio.size
    energies = []
    for start in range(0, n - frame + 1, frame):
        chunk = audio[start:start + frame]
        energies.append(float(np.sqrt(np.mean(chunk ** 2))))
    if not energies:
        return audio
    keep = [i for i, e in enumerate(energies) if e >= thresh]
    if not keep:
        return np.empty(0, dtype=np.float32)
    first = keep[0] * frame
    last = min(n, (keep[-1] + 1) * frame)
    return audio[first:last]


def embed(audio):
    import torch
    clf = _get_classifier()
    wav = _to_float(audio)
    wav = _trim_silence(wav)
    if wav.size < 8000:
        raise ValueError("too little speech to embed")
    tensor = torch.from_numpy(wav).unsqueeze(0)
    lengths = torch.tensor([1.0])
    with torch.no_grad():
        emb = clf.encode_batch(tensor, lengths)
    vec = emb.squeeze().cpu().numpy().astype(np.float64)
    norm = float(np.linalg.norm(vec))
    if norm == 0:
        raise ValueError("empty embedding")
    return vec / norm


def embed_chunks(audio, chunk_seconds=5.0):
    wav = _to_float(audio)
    total = wav.size
    step = int(chunk_seconds * 16000)
    vecs = []
    for start in range(0, total, step):
        chunk = wav[start:start + step]
        if chunk.size < 16000:
            continue
        try:
            vecs.append(embed(chunk))
        except ValueError:
            continue
    if not vecs:
        raise ValueError("no usable speech chunks")
    vec = np.mean(vecs, axis=0)
    norm = float(np.linalg.norm(vec))
    if norm == 0:
        raise ValueError("empty embedding")
    return vec / norm


def enroll(audio, path=DEFAULT_PATH):
    vec = embed_chunks(audio)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez(path, embedding=vec, threshold=np.float64(THRESHOLD), created=float(time.time()))
    return vec


def load(path=DEFAULT_PATH):
    if not os.path.exists(path):
        return None
    data = np.load(path)
    return np.asarray(data["embedding"], dtype=np.float64)


def is_enrolled(path=DEFAULT_PATH):
    return os.path.exists(path)


def _threshold(path):
    try:
        data = np.load(path)
        if "threshold" in data:
            return float(data["threshold"])
    except Exception:
        pass
    return THRESHOLD


def verify(audio, path=DEFAULT_PATH):
    ref = load(path)
    if ref is None:
        return False, -1.0
    try:
        vec = embed(audio)
    except ValueError:
        return False, -2.0
    score = float(np.dot(ref, vec))
    return bool(score >= _threshold(path)), score
