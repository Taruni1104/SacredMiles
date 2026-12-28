FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN addgroup --system sacredmiles && adduser --system --ingroup sacredmiles sacredmiles
COPY app.py db.py cmail.py otp.py destination_media.py init_database.py migrate_price_reports.py ./
COPY database ./database
USER sacredmiles
EXPOSE 8080
CMD ["sh", "-c", "if [ \"${DB_BOOTSTRAP_ENABLED:-false}\" = true ]; then python init_database.py || exit 1; fi; if [ \"${DB_PRICE_REPORT_MIGRATION_ENABLED:-false}\" = true ]; then python migrate_price_reports.py || exit 1; fi; exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 1 --threads 4 --timeout 120 app:app"]
