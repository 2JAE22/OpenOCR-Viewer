import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";

function App() {
  const [file, setFile] = useState<File>(),
    [mode, setMode] = useState("both"),
    [dpi, setDpi] = useState("250");
  const [device, setDevice] = useState("auto"),
    [hardware, setHardware] = useState("…");
  const [status, setStatus] = useState<any>({}),
    [busy, setBusy] = useState(false),
    [url, setUrl] = useState("");
  useEffect(() => {
    fetch("/device")
      .then((r) => r.json())
      .then((d) => setHardware(d.device.toUpperCase()))
      .catch(() => setHardware("연결 실패"));
  }, []);
  function choose(f?: File) {
    if (busy) return;
    setUrl("");
    setStatus({});
    setFile(f);
  }
  async function run() {
    if (!file || busy) return;
    setBusy(true);
    setUrl("");
    setStatus({ stage: "파일 준비 중" });
    try {
      const kind = file.name
        .split(".")
        .pop()
        ?.toLowerCase()
        .replace("jpeg", "jpg");
      if (!["pdf", "png", "jpg"].includes(kind || "") || file.size > 52428800)
        throw Error("PDF, PNG, JPG 파일을 50 MiB 이하로 선택하세요.");
      let r = await fetch(
        "/jobs?" + new URLSearchParams({ mode, dpi, device, kind: kind! }),
        { method: "POST", body: file, headers: { "X-Local-OCR": "1" } },
      );
      let data = await r.json();
      if (!r.ok) throw Error(data.detail);
      const path = "/jobs/" + data.id + "/";
      while (true) {
        await new Promise((done) => setTimeout(done, 850));
        r = await fetch(path.slice(0, -1));
        const s = await r.json();
        if (!r.ok || s.error) throw Error(s.error || s.detail);
        setStatus(s);
        if (s.ready) {
          setUrl(path);
          break;
        }
      }
    } catch (e) {
      setStatus({ error: String(e) });
    } finally {
      setBusy(false);
    }
  }
  return (
    <main>
      <header>
        <b>
          <i>O</i> OpenOCR Viewer
        </b>
        <small>●　로컬 실행　/　{hardware}</small>
      </header>
      <section>
        <h1>문서에서 텍스트 추출</h1>
        <p>원본과 인식한 글자를 같은 위치에서 대조하세요.</p>
        <fieldset disabled={busy}>
          <label
            className="drop"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              choose(e.dataTransfer.files[0]);
            }}
          >
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={(e) => choose(e.target.files?.[0])}
            />
            <svg
              width="36"
              height="36"
              viewBox="0 0 32 32"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path d="M16 22V4 M8 12L16 4 24 12 M4 20V27H28V20" />
            </svg>
            <b>{file?.name || "파일을 끌어 놓거나 클릭해서 선택하세요"}</b>
            <span>
              {file
                ? (file.size / 1048576).toFixed(2) + " MiB · 다른 파일 선택"
                : "PDF · JPG · PNG　/　최대 50 MiB, 100쪽"}
            </span>
          </label>
          <div className="options">
            <label>
              인식 모델
              <select value={mode} onChange={(e) => setMode(e.target.value)}>
                <option value="both">CTC + AR 비교</option>
                <option value="ctc">CTC</option>
                <option value="ar">AR</option>
              </select>
            </label>
            <label>
              PDF 해상도
              <select
                disabled={!!file && !/\.pdf$/i.test(file.name)}
                value={dpi}
                onChange={(e) => setDpi(e.target.value)}
              >
                {[150, 200, 250, 300].map((n) => (
                  <option key={n} value={n}>
                    {n} DPI
                  </option>
                ))}
              </select>
            </label>
            <label>
              실행 장치
              <select
                value={device}
                onChange={(e) => setDevice(e.target.value)}
              >
                <option value="auto">자동 · GPU 우선</option>
                <option value="cpu">CPU</option>
              </select>
            </label>
          </div>
          <button disabled={!file || busy} onClick={run}>
            {busy ? "처리 중…" : "OCR 실행"}
          </button>
        </fieldset>
        <div role="status">
          {status.error ? (
            <p className="error">{status.error}</p>
          ) : (
            status.stage && (
              <p>
                {status.stage}　{status.device?.toUpperCase()}{" "}
                {status.fallback && " · GPU 오류로 CPU 전환"}{" "}
                {status.total &&
                  " · " + status.done + " / " + status.total + "쪽"}
              </p>
            )
          )}
          {busy && (
            <progress
              value={status.total ? status.done : undefined}
              max={status.total || 1}
            />
          )}
        </div>
        {url && (
          <>
            <a
              className="open"
              href={url + "viewer.html"}
              target="_blank"
              rel="noreferrer"
            >
              원본과 결과 대조하기 ↗
            </a>
            <div className="downloads">
              {[
                "results.zip",
                "viewer.html",
                ...(status.mode === "both"
                  ? ["ctc", "ar"]
                  : [status.mode]
                ).flatMap((m) => [m + ".txt", m + ".json"]),
              ].map((n) => (
                <a key={n} href={url + n} download={n}>
                  {n}
                </a>
              ))}
            </div>
          </>
        )}
      </section>
      <aside>
        첫 사용 시 모델을 다운로드합니다. 다음 문서를 실행하기 전에 필요한
        결과를 저장하세요.
      </aside>
    </main>
  );
}
createRoot(document.getElementById("app")!).render(<App />);
