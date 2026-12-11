FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
RUN useradd --create-home appuser
USER appuser
EXPOSE 8082
# Un solo worker: prometheus_client guarda las metricas en memoria del proceso
CMD ["gunicorn", "-w", "1", "--threads", "4", "-b", "0.0.0.0:8082", "app:app"]
