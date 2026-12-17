"""Run against a local instance with a synthetic document. Requires Pillow."""

import io
import json
import time
import zipfile
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont


def check(kind, mode):
    page = Image.new("RGB", (900, 420), "white")
    ImageDraw.Draw(page).text(
        (50, 120), "OPEN OCR 2026", fill="black", font=ImageFont.load_default(size=72)
    )
    buf = io.BytesIO()
    page.save(buf, kind.upper(), resolution=150)
    url = "http://127.0.0.1:8501/jobs"
    req = Request(
        f"{url}?mode={mode}&dpi=150&kind={kind}&device=auto",
        data=buf.getvalue(),
        headers={"X-Local-OCR": "1", "Content-Type": "application/octet-stream"},
    )
    job = url + "/" + json.load(urlopen(req))["id"]
    for _ in range(600):
        status = json.load(urlopen(job))
        assert "error" not in status, status
        if status.get("ready"):
            break
        time.sleep(1)
    assert status.get("ready"), status
    print(status, flush=True)
    with zipfile.ZipFile(io.BytesIO(urlopen(job + "/results.zip").read())) as z:
        assert b"data:image/png" in z.read("viewer.html")
        for m in ["ar", "ctc"] if mode == "both" else [mode]:
            assert "2026" in z.read(m + ".txt").decode(), z.read(m + ".txt")
            assert json.loads(z.read(m + ".json"))["pages"][0]["regions"]
            assert z.read(m + "/page-001.txt") == z.read(m + ".txt")


if __name__ == "__main__":
    check("pdf", "both")
    check("png", "ar")
