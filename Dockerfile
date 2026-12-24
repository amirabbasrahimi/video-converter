FROM ubuntu:24.04 AS base

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    HOME=/home/app \
    PATH=/opt/venv/bin:$PATH

RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg \
      python3 \
      python3-venv \
      python3-setuptools \
      python3-wheel \
      python3-fastapi \
      python3-uvicorn \
      python3-multipart \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv --system-site-packages /opt/venv \
    && groupadd --system app \
    && useradd --system --gid app --create-home --home-dir /home/app app

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src

# Install only this local project. Runtime dependencies are provided by Ubuntu's
# signed repositories and exposed through the venv; no PyPI build isolation.
RUN pip install --no-build-isolation --no-deps .

FROM base AS web

ENV VIDEO_CONVERTER_DOCKER=1 \
    VIDEO_CONVERTER_ALLOWED_ROOTS=/input:/output

EXPOSE 8765

USER app:app

CMD ["python", "-m", "uvicorn", "videoconverter.web.app:app", "--host", "0.0.0.0", "--port", "8765"]

FROM base AS cli

USER app:app

ENTRYPOINT ["python", "-m", "videoconverter", "--cli"]
