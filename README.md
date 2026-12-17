# OpenOCR Viewer

[한국어 사용법](README.ko.md)

Run [OpenOCRv2](https://huggingface.co/Yesianrohn/OpenOCRv2) on your own computer and review each recognized line beside its source. This independent viewer uses a Korean interface. It supports PDF, JPEG and PNG input, AR and CTC recognition, and a self-contained HTML report that opens offline.

## Quick start

Install Docker with Compose v2.30+ and start Docker Desktop or Docker Engine. On Windows choose Linux containers. Download and extract the repository ZIP, or run

```sh
git clone https://github.com/2JAE22/OpenOCR-Viewer.git
cd OpenOCR-Viewer
docker compose up -d --build
```

Open [localhost:8501](http://localhost:8501). The default build runs on CPU. To let the launcher try NVIDIA first, use `start.bat` on Windows or `sh start.sh` on Linux and macOS. The first build and first OCR job need internet access. Docker caches model files in a named volume. Allow several GB of disk space, especially for CUDA.

| Environment | Setup |
| --- | --- |
| Linux or Windows with NVIDIA | Use the GPU command below with NVIDIA Container Toolkit or GPU-enabled Docker Desktop under WSL2. |
| Linux, Windows or Mac with Docker | CPU build. On Apple Silicon use a Linux ARM64-capable Docker installation. |
| Native Python | Optional instructions below. Apple MPS is experimental and unavailable inside this Docker build. |

```sh
docker compose -f compose.yaml -f compose.gpu.yaml up -d --build
```

The GPU build targets CUDA 12.6. If GPU initialization fails before the app starts, use the CPU command. Auto mode retries inference on CPU after a GPU runtime error. The header displays available hardware and the job status shows the device actually used. Run `docker compose down` to stop. Set the PORT environment variable to change the host port.

## Review a document

1. Select a file, a recognizer or both, and a PDF resolution. Start with 200 or 250 DPI. Images use their original dimensions.
2. Choose **OCR 실행**. Click **원본과 결과 대조하기** when ready. Hover over either pane and click to pin a region. Switch models, zoom or use the arrow keys to navigate pages and regions. Red indicates a score below 0.9. A score is not a verified accuracy measure.
3. Download TXT, JSON, HTML or the ZIP with all formats and per-page text. Save results before starting a new job. The HTML embeds the page images. Treat the report and downloads as copies of your document.

For single-user local use. Keep the loopback binding. There is no user authentication. One job runs at a time. Limits are 50 MiB per input, 100 pages, 18 megapixels per page, 10,000 pixels per side and about 350 MB of encoded page images. Use smaller files or lower DPI if needed. Temporary inputs are removed after processing. The latest results remain in temporary storage until replaced or the service exits. Only model files are fetched from Hugging Face. Model code runs locally after SHA-256 verification against `sha256.json`. The app does not send documents to an OCR service.

## Development

Use Python 3.11, Node.js 24 and a platform-compatible [PyTorch](https://pytorch.org/get-started/locally/) installation. In a virtual environment, from the repository root, run

```sh
npm ci
npm run build
python -m pip install -r requirements.txt
python -m uvicorn server:app --host 127.0.0.1 --port 8501 --no-access-log
```

In a second terminal with Pillow installed, run `python smoke.py` against an idle instance. It submits a generated PDF and PNG and replaces previous results. The CPU test also runs in GitHub Actions. A version tag matching `v*` triggers a GHCR publishing job for amd64 CPU and CUDA images after the test passes.

## Credits

The upstream [OpenOCRv2 model and code](https://huggingface.co/Yesianrohn/OpenOCRv2/tree/e315659c76f611c02b1062e11cc95d4d71aab605) are marked Apache-2.0 by their publisher and are downloaded separately. This project is independent of the model authors. Third-party packages retain their own licenses.

## License

The original viewer code is licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for attribution. The license applies to the viewer code independently of the upstream model and third-party dependencies.
