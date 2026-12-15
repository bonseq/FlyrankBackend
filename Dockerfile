# Multi-stage Dockerfile: install dependencies in a builder stage, then copy
# only the clean virtualenv and application files into a slim runtime image.
FROM python:3.12-slim AS builder

WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip setuptools wheel 2>/dev/null || true \
    && find /opt/venv -type d -name "__pycache__" -exec rm -rf {} +


FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Remove system pip from runtime image to keep the final image smaller.
RUN rm -rf /usr/local/lib/python3.12/ensurepip /usr/local/lib/python3.12/site-packages/pip* /usr/local/bin/pip* \
    && adduser --disabled-password --gecos "" appuser

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY main.py database.py models.py ./
COPY sql ./sql

USER appuser
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
