FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
WORKDIR /app
COPY scripts/probe.lock .
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    libatomic1 libasound2 libatk-bridge2.0-0 libatk1.0-0 libatspi2.0-0 libcairo2 \
    libcups2 libdbus-1-3 libdrm2 libgbm1 libnspr4 libnss3 libpango-1.0-0 libx11-6 \
    libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 \
    fonts-dejavu-core && rm -rf /var/lib/apt/lists/* && useradd -m monitor
RUN pip install --no-cache-dir -r probe.lock && playwright install --only-shell chromium
COPY scripts/probe.py .
USER monitor
CMD ["python","probe.py"]
