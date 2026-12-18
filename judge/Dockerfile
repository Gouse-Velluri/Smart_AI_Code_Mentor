FROM python:3.12-slim
RUN useradd --create-home --uid 10001 runner
WORKDIR /workspace
USER runner
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "/workspace/main.py"]
