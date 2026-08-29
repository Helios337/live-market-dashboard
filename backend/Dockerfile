FROM python:3.12-slim

# Run as non-root. The SQLite fallback file lives under /app/data.
RUN useradd --create-home appuser
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p data && chown -R appuser:appuser /app
USER appuser

EXPOSE 4300
# Honor BACKEND_PORT (default 4300) so compose/env can override.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${BACKEND_PORT:-4300}"]
