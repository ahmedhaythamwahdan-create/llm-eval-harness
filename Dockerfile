FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["python", "-m", "harness.cli", "--dataset", "datasets/support_triage.json", "--output", "reports/latest.md"]
