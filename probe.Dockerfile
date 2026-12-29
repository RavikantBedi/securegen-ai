FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a AS gbm
# Build only GBM without Gallium, WebGPU, LLVM or XML parsers.
RUN echo "deb-src http://deb.debian.org/debian trixie-backports main" >/etc/apt/sources.list.d/backports.list && \
    apt-get update && apt-get install -y --no-install-recommends build-essential meson pkg-config python3-mako python3-yaml python3-packaging libdrm-dev libexpat1-dev bison flex && \
    cd /tmp && apt-get source mesa && cd mesa-*/ && \
    PATH=/usr/bin:/bin meson setup build -Dplatforms=[] -Dgallium-drivers=[] -Dvulkan-drivers=[] -Dglx=disabled -Degl=disabled -Dgbm=enabled -Dllvm=disabled -Dopengl=false -Dgles1=disabled -Dgles2=disabled && \
    PATH=/usr/bin:/bin ninja -C build -j3 src/gbm/libgbm.so.1.0.0 && cp build/src/gbm/libgbm.so.1.0.0 /libgbm.so.1
FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a
WORKDIR /app
COPY scripts/probe.lock .
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    libatomic1 libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64 libcairo2 \
    libcups2t64 libdbus-1-3 libdrm2 libexpat1 libnspr4 libnss3 libpango-1.0-0 libx11-6 \
    libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 \
    fonts-dejavu-core && rm -rf /var/lib/apt/lists/* && useradd -m monitor
RUN pip install --no-cache-dir -r probe.lock && playwright install --only-shell chromium
COPY --from=gbm /libgbm.so.1 /usr/lib/libgbm.so.1
COPY scripts/probe.py .
USER monitor
CMD ["python","probe.py"]
