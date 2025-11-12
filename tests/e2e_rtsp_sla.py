import time, statistics, cv2, numpy as np, requests

API = "http://localhost:8000"
VIDEO = "data/amostra.mp4"

def encode_jpg(frame):
    ok, buf = cv2.imencode(".jpg", frame); assert ok
    return buf.tobytes()

def test_predict_sla():
    cap = cv2.VideoCapture(VIDEO)
    samples = []
    for _ in range(50):
        ok, frame = cap.read()
        if not ok: break
        jpg = encode_jpg(frame)
        t0 = time.perf_counter()
        r = requests.post(f"{API}/predict", files={"file": ("f.jpg", jpg, "image/jpeg")}, timeout=5)
        r.raise_for_status()
        samples.append((time.perf_counter() - t0)*1000.0)
        time.sleep(0.01)
    cap.release()
    assert len(samples) >= 20
    p95 = float(np.percentile(samples, 95))
    print("p95(ms)=", p95, "mean=", statistics.mean(samples))
    assert p95 < 120.0
