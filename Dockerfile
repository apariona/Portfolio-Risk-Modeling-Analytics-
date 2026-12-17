# Black Swan in a container: synthetic data only, no market data inside or downloaded.
# Build: docker build -t black-swan .    Run: docker run -p 7860:7860 black-swan    Open: http://localhost:7860
# Also used for the hosted demo on Hugging Face Spaces (port 7860, non-root user with UID 1000).

FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV BLACKSWAN_DATA=synthetic \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=7860
RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements.txt requirements-app.txt ./
RUN pip install --no-cache-dir -r requirements-app.txt
COPY --chown=user . .
COPY --from=web --chown=user /web/dist web/dist
USER user
EXPOSE 7860
CMD ["sh", "-c", "exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT}"]
