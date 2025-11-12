from __future__ import annotations
import os, time, json, base64, threading, queue, logging
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional

import numpy as np, cv2
from fastapi import FastAPI, File, UploadFile, Body, Request
from fastapi.responses import JSONResponse, StreamingResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exceptions import RequestValidationError
from prometheus_client import Histogram, Counter, Gauge, generate_latest, CollectorRegistry, CONTENT_TYPE_LATEST

from app.feature_encoder import FeatureEncoder
from app.embedding_store import EmbeddingStore

APP_NAME = os.getenv("APP_NAME", "VAR DSS Realtime")
APP_VERSION = os.getenv("APP_VERSION", "1.1.0")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
SSE_SILENCE_ALERT_SEC = int(os.getenv("SSE_SILENCE_ALERT_SEC", "10"))

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO),
                    format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("var-dss")

MODEL_PATH = os.getenv("YOLO_MODEL_PATH", "yolov8n.pt")
model, yolo_available = None, False

def try_load_yolo():
    global model, yolo_available
    try:
        from ultralytics import YOLO
        model = YOLO(MODEL_PATH)
        yolo_available = True
        logger.info(f"YOLO carregado: {MODEL_PATH}")
    except Exception as e:
        yolo_available = False
        logger.warning(f"YOLO indisponível ({e}). Fallback com similaridade.")

encoder: Optional[FeatureEncoder] = None
store: Optional[EmbeddingStore] = None

event_q: "queue.Queue[Dict[str, Any]]" = queue.Queue()
stop_flag = {"run": False}
last_event_ts = 0.0
flag_log: list[Dict[str, Any]] = []

registry = CollectorRegistry()
REQ_LAT = Histogram("var_request_latency_seconds", "Latency by route", ["route"], registry=registry,
                    buckets=(0.01,0.02,0.05,0.1,0.2,0.5,1,2,5))
REQ_TOTAL = Counter("var_request_total", "Requests by route", ["route"], registry=registry)
REQ_ERR   = Counter("var_request_errors_total", "Errors by route", ["route"], registry=registry)
SSE_SILENCE = Gauge("var_sse_silence_seconds", "Seconds since last SSE event", registry=registry)
REF_COUNT = Gauge("var_reference_count", "Number of reference items", registry=registry)
EMB_VERSION = Gauge("var_embedding_version", "Embedding bank version", registry=registry)
READY = Gauge("var_ready", "App readiness", registry=registry)

def timed(route):
    def deco(fn):
        async def wrapper(*args, **kwargs):
            REQ_TOTAL.labels(route).inc()
            start = time.perf_counter()
            try:
                resp = await fn(*args, **kwargs)
                return resp
            except Exception:
                REQ_ERR.labels(route).inc()
                raise
            finally:
                REQ_LAT.labels(route).observe(time.perf_counter() - start)
        return wrapper
    return deco

def timed_sync(route):
    def deco(fn):
        def wrapper(*args, **kwargs):
            REQ_TOTAL.labels(route).inc()
            start = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            except Exception:
                REQ_ERR.labels(route).inc()
                raise
            finally:
                REQ_LAT.labels(route).observe(time.perf_counter() - start)
        return wrapper
    return deco

def encode_img(img_bgr: np.ndarray) -> np.ndarray:
    return encoder.encode(img_bgr)

def classify(img_bgr: np.ndarray) -> tuple[str, float]:
    det_score = 0.5
    if yolo_available and model is not None:
        try:
            res = model.predict(source=img_bgr, verbose=False)[0]
            det_score = max([float(x.conf) for x in res.boxes] or [0.1])
        except Exception as e:
            logger.debug(f"YOLO predict falhou: {e}")

    vec = encode_img(img_bgr)
    qs = store.query(vec, k=3)
    best_label = "normal"
    best_sim = 0.0
    for it in qs:
        if it["score"] > best_sim:
            best_sim = it["score"]
            best_label = it["label"]
    if best_sim > 0.80 and det_score > 0.40 and best_label in ("penalti", "falta"):
        return best_label, max(best_sim, det_score)
    return "normal", max(best_sim, det_score)

@asynccontextmanager
async def lifespan(app: FastAPI):
    global encoder, store, last_event_ts
    logger.info(f"Iniciando {APP_NAME} v{APP_VERSION}")
    try_load_yolo()
    encoder = FeatureEncoder()
    dim = 512 if encoder.clip_ok else 96
    store = EmbeddingStore(dim=dim, data_dir=os.getenv("REFS_DIR", "data/refs"), cooldown_s=int(os.getenv("REFS_COOLDOWN","300")))
    store.load()
    REF_COUNT.set(len(store.labels))
    EMB_VERSION.set(store.version)
    last_event_ts = time.time()
    READY.set(1)

    stop_watchdog = {"run": True}
    def sse_watchdog():
        while stop_watchdog["run"]:
            SSE_SILENCE.set(max(0.0, time.time() - last_event_ts))
            time.sleep(1.0)
    t = threading.Thread(target=sse_watchdog, daemon=True)
    t.start()

    yield
    stop_watchdog["run"] = False
    READY.set(0)
    logger.info("Encerrando aplicação.")

app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ALLOW_ORIGINS","*").split(","),
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

class ReferenceItem(BaseModel):
    label: str
    image_b64: str

class IngestReq(BaseModel):
    source: str

class FlagItem(BaseModel):
    ts: float
    decision: str
    expected: str
    comment: str | None = None

from fastapi import HTTPException
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": str(exc.detail), "path": request.url.path, "timestamp": time.time()})

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": "ValidationError", "details": exc.errors(), "timestamp": time.time()})

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error @ {request.url.path}: {exc}")
    return JSONResponse(status_code=500, content={"error": "InternalServerError", "timestamp": time.time()})

# Health sem parâmetros
@app.get("/health", tags=["Platform"], summary="Health check")
def health():
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": APP_VERSION,
        "model_loaded": bool(yolo_available),
        "refs": len(store.labels) if store else 0,
        "ready": bool(READY._value.get()),
    }

@app.get("/ready")
@timed_sync("/ready")
def ready():
    return {"ready": int(READY._value.get())}

@app.get("/metrics")
def metrics():
    data = generate_latest(registry)
    return PlainTextResponse(data.decode("utf-8"), media_type=CONTENT_TYPE_LATEST)

@app.get("/")
@timed_sync("/")
def root():
    return {"name": APP_NAME, "version": APP_VERSION}

@app.post("/reference/add")
@timed("/reference/add")
async def add_reference(item: ReferenceItem):
    img_bytes = base64.b64decode(item.image_b64)
    img = cv2.imdecode(np.frombuffer(img_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return JSONResponse(status_code=400, content={"error": "Imagem inválida"})
    vec = encode_img(img)
    try:
        store.add_item(item.label, vec)
    except RuntimeError as e:
        return JSONResponse(status_code=429, content={"error": str(e)})
    REF_COUNT.set(len(store.labels))
    EMB_VERSION.set(store.version)
    return {"ok": True, "refs": len(store.labels), "version": int(store.version)}

@app.post("/ingest/start")
@timed("/ingest/start")
def ingest_start(req: IngestReq):
    if stop_flag["run"]:
        return {"ok": False, "msg": "já em execução"}
    stop_flag["run"] = True

    def loop():
        global last_event_ts
        cap = cv2.VideoCapture(req.source)
        if not cap.isOpened():
            event_q.put({"ts": time.time(), "error": "Fonte indisponível", "source": req.source})
            stop_flag["run"] = False
            return
        try:
            while stop_flag["run"] and cap.isOpened():
                ok, frame = cap.read()
                if not ok:
                    break
                label, score = classify(frame)
                if label != "normal" or score > 0.85:
                    evt = {"ts": time.time(), "decision": label, "score": float(score)}
                    event_q.put(evt)
                    last_event_ts = evt["ts"]
                time.sleep(0.02)
        finally:
            cap.release()

    threading.Thread(target=loop, daemon=True).start()
    return {"ok": True}

@app.post("/ingest/stop")
@timed("/ingest/stop")
def ingest_stop():
    stop_flag["run"] = False
    return {"ok": True}

@app.get("/events/stream")
@timed_sync("/events/stream")
def events_stream():
    def gen():
        global last_event_ts
        while True:
            try:
                evt = event_q.get(timeout=1.0)
                last_event_ts = evt.get("ts", time.time())
                yield f"data: {json.dumps(evt)}\n\n"
            except queue.Empty:
                yield ":\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")

# Predict: recebe arquivo OU base64
@app.post("/predict", tags=["VAR"], summary="Predição de lance em imagem")
@timed("/predict")
async def predict(
    file: UploadFile = File(None),
    image_b64: str = Body(None),
):
    metrics = {"predict_total": 0}
    metrics["predict_total"] += 1
    if file is None and not image_b64:
        return JSONResponse(status_code=400, content={"error": "Envie 'file' (JPG/PNG) ou 'image_b64'"})
    if file:
        img_bytes = await file.read()
    else:
        img_bytes = base64.b64decode(image_b64)
    img = cv2.imdecode(np.frombuffer(img_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return JSONResponse(status_code=400, content={"error": "Imagem inválida"})
    label, score = classify(img)
    return {
        "decision": label,
        "score": round(float(score), 4),
        "timestamp": time.time(),
        "model": "yolo+clip" if yolo_available and encoder.clip_ok else "clip-only" if encoder.clip_ok else "fallback",
    }

@app.post("/flag")
@timed("/flag")
async def flag(item: dict = Body(...)):
    flag_log.append(item)
    return {"ok": True, "count": len(flag_log)}
