FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir gunicorn==23.0.0 && useradd --create-home --uid 10001 appuser
COPY app.py index.html /app/
USER appuser
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --threads 4 --access-logfile /dev/null app:app"]
