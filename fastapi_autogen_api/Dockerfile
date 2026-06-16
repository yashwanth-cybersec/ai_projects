FROM python:3.10-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

EXPOSE 8000

ENV PYTHONUNBUFFERED=1

# Command to run uvicorn server
CMD ["python", "-m", "uvicorn", "fastapi_autogen_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
