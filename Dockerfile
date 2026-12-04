FROM node:22-bookworm-slim AS dashboard
WORKDIR /web
COPY apps/dashboard/package*.json ./
RUN npm ci --no-audit --no-fund
COPY apps/dashboard/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS native
RUN apt-get update && apt-get install -y --no-install-recommends g++ cmake ninja-build && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir -r requirements.txt
COPY CMakeLists.txt ./
COPY core/ core/
RUN cmake -S . -B build -G Ninja -DROBOLINK_TESTS=OFF -DCMAKE_BUILD_TYPE=Release && cmake --build build -j2

FROM python:3.12-slim-bookworm
RUN groupadd --gid 10001 robot && useradd --uid 10001 --gid robot --create-home robot
WORKDIR /app
COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=native /app/build/robolink_native*.so /app/native/
COPY --from=dashboard /web/dist/ /app/apps/dashboard/dist/
COPY services/ services/
COPY docs/ docs/
ENV PYTHONPATH=/app/native:/app PYTHONUNBUFFERED=1 PORT=8000 MAX_SESSIONS=8
USER robot
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request,os; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/api/ready')"
CMD ["sh","-c","exec uvicorn services.gateway.app:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --ws-max-size 1024 --timeout-keep-alive 5 --no-access-log"]
