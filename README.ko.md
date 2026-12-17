# OpenOCR Viewer 사용법

PDF와 사진을 내 컴퓨터에서 인식하고 원본과 추출한 글자를 한 줄씩 대조하는 프로그램입니다. OpenOCRv2를 사용하는 독립 프로젝트입니다.

## 시작하기

1. Docker Desktop 또는 Docker Engine과 Compose 2.30 이상을 설치하고 실행합니다. Windows에서는 Linux 컨테이너를 사용합니다.
2. GitHub에서 **Code → Download ZIP**을 선택하고 압축을 풉니다.
3. Windows에서는 `start.bat`, macOS에서는 `start.command`를 실행합니다. Linux나 Mac 터미널에서는 프로젝트 폴더에서 `sh start.sh`를 실행할 수 있습니다.
4. 브라우저로 [localhost:8501](http://localhost:8501)을 엽니다. 처음에는 이미지 빌드와 모델 다운로드에 시간이 걸립니다. 모델 파일은 Docker 볼륨에 보관합니다.

실행 스크립트가 NVIDIA 장치를 찾으면 GPU 구성을 먼저 시도합니다. GPU용 Docker 실행에는 Linux의 NVIDIA Container Toolkit 또는 Windows의 WSL2 GPU 구성이 필요합니다. Mac의 Docker에서는 CPU를 사용합니다. 네이티브 Apple MPS는 실험적입니다. Windows와 macOS에서의 동작은 아직 직접 검증하지 않았습니다.

| 직접 실행할 때 | 프로젝트 폴더에서 입력하는 명령 |
| --- | --- |
| CPU | `docker compose up -d --build` |
| NVIDIA GPU | `docker compose -f compose.yaml -f compose.gpu.yaml up -d --build` |
| 종료 | `docker compose down` |

## 검토하고 저장하기

- PDF, JPG, PNG 한 개를 선택합니다. 최대 50 MiB, PDF 100쪽, 페이지별 1,800만 픽셀까지 지원합니다. 큰 문서는 나누거나 해상도를 줄이세요.
- CTC와 AR을 함께 선택하면 같은 위치에서 인식 결과를 바꿔 볼 수 있습니다. PDF는 200~250 DPI부터 사용해 보세요.
- **OCR 실행**을 누르고 완료되면 **원본과 결과 대조하기**를 엽니다. 마우스를 올리면 같은 영역이 강조되고 클릭하면 하단에 인식한 글자가 고정됩니다.
- 좌우 화살표는 페이지를, 위아래는 인식 영역을 바꿉니다. 빨간색은 인식 점수 0.9 미만입니다. 중요 정보는 원본을 확인하세요.
- **results.zip**에는 전체 및 페이지별 텍스트, 좌표와 점수가 담긴 JSON, 오프라인 뷰어가 포함됩니다. 다음 작업을 시작하거나 앱을 종료하기 전에 저장하세요.

개인용 로컬 앱이며 별도 로그인이 없습니다. 외부 네트워크에 노출하지 마세요. 문서는 로컬에서 처리하며 처리 후 임시 입력 파일을 삭제합니다. 결과는 새 작업을 시작하거나 서비스를 종료할 때까지 임시로 보관합니다. HTML에 원본 이미지가 포함되므로 공유할 때 주의하세요. 모델 최초 다운로드에는 인터넷이 필요합니다.

## 라이선스

뷰어 자체 코드에는 [Apache License 2.0](LICENSE)을 적용합니다. [OpenOCRv2 모델 카드](https://huggingface.co/Yesianrohn/OpenOCRv2/blob/e315659c76f611c02b1062e11cc95d4d71aab605/README.md)에도 Apache-2.0이 명시돼 있습니다. 원본 가중치와 모델 코드는 앱에서 처음 사용할 때 별도로 내려받습니다. 출처는 [NOTICE](NOTICE)에 기록했습니다. 다른 의존성에는 각각의 라이선스가 적용됩니다.
