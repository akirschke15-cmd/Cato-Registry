FROM python:3.11-slim

WORKDIR /app

# Create non-root user for security
RUN groupadd -r waypoint && useradd -r -g waypoint -d /app -s /sbin/nologin waypoint

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Switch to non-root user
USER waypoint

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
