# ---- base: app code + runtime dependencies ----
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# ---- test: used by Jenkins to run unit tests (docker build --target test) ----
FROM base AS test
RUN pip install --no-cache-dir -r requirements-dev.txt
CMD ["python", "-m", "pytest", "-v", "tests", "--junitxml=/app/reports/junit-unit.xml"]

# ---- runtime: the image that actually gets deployed ----
FROM base AS runtime
RUN useradd --create-home appuser
USER appuser
EXPOSE 5000
# Docker marks the container "healthy" only once /health answers. The deploy script waits for this.
HEALTHCHECK --interval=3s --timeout=3s --start-period=5s --retries=10 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)"
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
