"""Local OpenOCRv2 inference and standalone report generation."""

import base64
import hashlib
import importlib.util
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import pypdfium2 as pdfium
import torch
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
REV = "e315659c76f611c02b1062e11cc95d4d71aab605"
URL = f"https://huggingface.co/Yesianrohn/OpenOCRv2/resolve/{REV}/"


def model_file(name):
    # 최초 실행 시 모델 파일만 내려받고, 실행 전 SHA-256을 대조합니다.
    path = Path(os.getenv("MODEL_DIR", ROOT / ".models")) / name
    expected = json.loads((ROOT / "sha256.json").read_text())[name]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print("다운로드", name, flush=True)
        temp = path.with_suffix(".part")
        with urlopen(URL + name, timeout=120) as response, temp.open("wb") as out:
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
        temp.replace(path)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"파일 검증 실패. 삭제 후 재실행하세요. {path}")
    return path


def load_model(name):
    config = model_file(name + "/config.json")
    weights = model_file(name + "/model.safetensors")
    module, cls = json.loads(config.read_text())["auto_map"]["AutoModel"].split(".")
    spec = importlib.util.spec_from_file_location(module, model_file(module + ".py"))
    code = importlib.util.module_from_spec(spec)
    sys.modules[module] = code
    spec.loader.exec_module(code)
    return (
        getattr(code, cls).from_pretrained(weights.parent, local_files_only=True).eval()
    )


def device_name():
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def render(path, dpi):
    def check(w, h):
        if w * h > 18000000 or max(w, h) > 10000:
            raise ValueError("페이지가 너무 큽니다. DPI를 낮춰 주세요.")

    if path.suffix == ".pdf":
        with pdfium.PdfDocument(path) as doc:
            if not 1 <= len(doc) <= 100:
                raise ValueError("PDF는 1~100쪽까지 지원합니다.")
            for i in range(len(doc)):
                p = doc[i]
                check(*(v * dpi / 72 for v in p.get_size()))
                bmp = p.render(scale=dpi / 72)
                image = bmp.to_pil().convert("RGB")
                bmp.close()
                p.close()
                yield image, len(doc)
    else:
        with Image.open(path, formats=["PNG", "JPEG"]) as im:
            check(*im.size)
            yield ImageOps.exif_transpose(im).convert("RGB"), 1


def process(path, mode, dpi, device, state):
    modes = ["ctc", "ar"] if mode == "both" else [mode]
    folder = path.parent
    state.update(device=device, stage="모델 준비 중", done=0)
    det = load_model("det").to(device)
    models = {k: load_model("rec_" + k).to(device) for k in modes}
    pages = []
    details = {k: [] for k in modes}
    head, tail = (
        (ROOT / "viewer.template.html").read_text("utf8").split("<!--IMAGES-->")
    )
    with (folder / "viewer.html").open("w", encoding="utf8") as f:
        f.write(head)
        for n, (image, total) in enumerate(render(path, dpi), 1):
            state.update(total=total, stage="인식 중")
            data = {"size": image.size}
            buf = io.BytesIO()
            image.save(buf, "PNG", compress_level=2)
            f.write(
                f'<script type="application/octet-stream" id="img{n}">'
                + base64.b64encode(buf.getvalue()).decode()
                + "</script>\n"
            )
            if f.tell() > 350_000_000:
                raise ValueError(
                    "뷰어가 너무 큽니다. 문서를 나누거나 DPI를 낮춰 주세요."
                )
            for k, rec in models.items():
                start = time.monotonic()
                output = det.ocr(
                    np.asarray(image), rec, reading_order="layout", deduplicate=True
                )
                regions = []
                data[k] = []
                for j, r in enumerate(output["regions"], 1):
                    quad = np.asarray(r["quad"]).tolist()
                    score = float(r["rec_score"])
                    regions.append(
                        dict(
                            id=j,
                            text=r["text"],
                            quad=quad,
                            rec_score=score,
                            det_score=float(r["det_score"]),
                        )
                    )
                    data[k].append(
                        [j, r["text"], score, *[c for xy in quad for c in xy]]
                    )
                details[k].append(
                    dict(
                        page=n,
                        size_px=image.size,
                        seconds=round(time.monotonic() - start, 3),
                        regions=regions,
                    )
                )
            pages.append(data)
            state.update(done=n)
        payload = json.dumps([path.name, pages], ensure_ascii=False).replace(
            "<", r"\u003c"
        )
        f.write(tail.replace("/*DATA*/", payload))
    state.update(stage="결과 저장 중")
    for k, items in details.items():
        lines = ["\n".join(r["text"] for r in p["regions"]) for p in items]
        (folder / f"{k}.txt").write_text("\n\f\n".join(lines), encoding="utf8")
        report = dict(mode=k, device=device, revision=REV, pages=items)
        (folder / f"{k}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
        )
    with zipfile.ZipFile(folder / "results.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name in [
            "viewer.html",
            *[k + ext for k in modes for ext in (".txt", ".json")],
        ]:
            z.write(folder / name, name)
        for k, items in details.items():
            for p in items:
                z.writestr(
                    f"{k}/page-{p['page']:03}.txt",
                    "\n".join(r["text"] for r in p["regions"]),
                )
