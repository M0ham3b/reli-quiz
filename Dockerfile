FROM python:3.14-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY schema.sql api_main.py persistence.py llm_adapter.py source_parser.py source_validation.py ./
COPY frontend/ frontend/
COPY source-material/ source-material/
COPY admin_generate_questions.py docker-entrypoint.sh ./

# Create data directory for SQLite
RUN mkdir -p /data && chmod +x docker-entrypoint.sh

ENV QUIZ_DB_PATH=/data/quiz.sqlite3
ENV FRONTEND_DIR=/app/frontend

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

ENTRYPOINT ["./docker-entrypoint.sh"]
