FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src HOME=/home/app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system app && useradd --system --gid app --create-home --home-dir /home/app app
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src

FROM base AS web
RUN pip install --no-cache-dir '.[web]'
ENV VIDEO_CONVERTER_DOCKER=1 VIDEO_CONVERTER_ALLOWED_ROOTS=/input:/output
EXPOSE 8765
USER app:app
CMD ["uvicorn", "videoconverter.web.app:app", "--host", "0.0.0.0", "--port", "8765"]

FROM base AS cli
RUN pip install --no-cache-dir .
USER app:app
ENTRYPOINT ["python", "-m", "videoconverter", "--cli"]