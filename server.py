import secrets
import tempfile
import threading
from pathlib import Path
from typing import Literal

import torch
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

import engine

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]"]
)
root = Path(__file__).resolve().parent
torch.set_num_threads(min(torch.get_num_threads(), 6))
lock = threading.Lock()
store = {}
limit = 50 * 1024 * 1024


@app.get("/")
def index():
    return FileResponse(root / "index.html")


@app.get("/app.js")
def script():
    return FileResponse(root / "app.js")


@app.get("/device")
def device():
    return {"device": engine.device_name()}


def run(path, mode, dpi, selected, state):
    try:
        target = engine.device_name() if selected == "auto" else "cpu"
        try:
            engine.process(path, mode, dpi, target, state)
        except RuntimeError:
            if target == "cpu":
                raise
            state.update(fallback=True)
        if state.get("fallback"):
            engine.process(path, mode, dpi, "cpu", state)
        state.update(stage="완료", ready=True)
    except Exception as exc:
        state.update(error=str(exc)[:400] or type(exc).__name__)
    finally:
        path.unlink(missing_ok=True)
        lock.release()


@app.post("/jobs")
async def submit(
    request: Request,
    mode: Literal["ar", "ctc", "both"],
    dpi: int,
    device: Literal["auto", "cpu"],
    kind: Literal["pdf", "png", "jpg"],
):
    if request.headers.get("x-local-ocr") != "1" or dpi not in (150, 200, 250, 300):
        raise HTTPException(400, "요청 설정을 확인하세요.")
    if not lock.acquire(False):
        raise HTTPException(409, "이전 작업이 진행 중입니다.")
    try:
        tmp = tempfile.TemporaryDirectory()
        path = Path(tmp.name) / ("document." + kind)
        with path.open("wb") as f:
            async for chunk in request.stream():
                if f.tell() + len(chunk) > limit:
                    raise HTTPException(413, "50 MiB 이하 파일을 선택하세요.")
                f.write(chunk)
        if not path.stat().st_size:
            raise HTTPException(400, "빈 문서입니다.")
        token = secrets.token_hex(20)
        state = dict(stage="준비 중", mode=mode)
        store.clear()
        store[token] = (tmp, state)
        threading.Thread(
            target=run, args=(path, mode, dpi, device, state), daemon=True
        ).start()
        return {"id": token}
    except BaseException:
        lock.release()
        raise


def job(token):
    if token not in store:
        raise HTTPException(404, "작업이 만료됐습니다.")
    return store[token]


@app.get("/jobs/{token}")
async def status(token: str):
    return job(token)[1].copy()


@app.get("/jobs/{token}/{name}")
async def download(token: str, name: str):
    tmp, state = job(token)
    path = Path(tmp.name) / name
    if (
        not state.get("ready")
        or name
        not in {
            "viewer.html",
            "results.zip",
            "ar.txt",
            "ctc.txt",
            "ar.json",
            "ctc.json",
        }
        or not path.is_file()
    ):
        raise HTTPException(404)
    return FileResponse(
        path, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    )
