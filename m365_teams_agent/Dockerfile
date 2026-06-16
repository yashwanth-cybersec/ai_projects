FROM python:3.10-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

EXPOSE 8080

ENV PYTHONUNBUFFERED=1

# Command to run uvicorn server
CMD ["python", "-m", "uvicorn", "m365_teams_agent.main:app", "--host", "0.0.0.0", "--port", "8080"]
