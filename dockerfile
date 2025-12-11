# Dockerfile
FROM python:3.10-slim

WORKDIR /app

# system deps (if needed)
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# copy only deps first for caching
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt

# copy app
COPY . /app

ENV PYTHONPATH=/app

# expose port
EXPOSE 8000

# default command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
