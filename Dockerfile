# Container image for the Inventory API.
#
# App Service deploys this project as code, not as a container, so this file
# is here for local runs and as the path to AKS later. Build and run:
#
#   docker build -t inventory-api .
#   docker run -p 8000:8000 -v inventory-data:/home/data inventory-api

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/home/data/inventory.db

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# The database lives on a volume so stopping the container does not wipe it.
VOLUME ["/home/data"]

# Run as a non-root user.
RUN useradd --create-home --uid 10001 apiuser \
    && mkdir -p /home/data \
    && chown -R apiuser:apiuser /home/data /srv
USER apiuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["gunicorn", "-w", "2", "-k", "uvicorn.workers.UvicornWorker", \
     "app.main:app", "--bind=0.0.0.0:8000", "--timeout", "120"]
