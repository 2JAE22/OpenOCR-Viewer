FROM node:24-slim AS ui
WORKDIR /ui
COPY package*.json ./
RUN npm ci
COPY app.tsx .
RUN npm run build

FROM python:3.11-slim
ARG TORCH_BUILD=cpu
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.9.1 --index-url https://download.pytorch.org/whl/${TORCH_BUILD} && pip install --no-cache-dir -r requirements.txt
RUN mkdir /models && chown 10001:10001 /models
ENV MODEL_DIR=/models
USER 10001:10001
COPY LICENSE NOTICE server.py engine.py index.html viewer.template.html sha256.json ./
COPY --from=ui /ui/app.js .
EXPOSE 8501
CMD ["uvicorn","server:app","--host","0.0.0.0","--port","8501","--no-access-log"]
