FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a AS base
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY backend/requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && useradd -m -u 10001 studio
FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a AS encoder
# Build just the local PNG -> H.264 path from signed Debian source packages.
RUN sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y --no-install-recommends build-essential nasm pkg-config libx264-dev zlib1g-dev && \
    cd /tmp && apt-get source ffmpeg && cd ffmpeg-*/ && \
    ./configure --disable-autodetect --disable-everything --disable-debug --disable-doc \
      --disable-network --disable-ffplay --enable-gpl --enable-libx264 --enable-zlib \
      --enable-protocol=file --enable-demuxer=image2,mov --enable-muxer=mp4,null \
      --enable-decoder=png,h264 --enable-encoder=libx264,wrapped_avframe --enable-parser=png,h264 \
      --enable-filter=fade,concat,scale,format,null,trim,setpts,fps && \
    make -j3 ffmpeg ffprobe && cp ffmpeg ffprobe /usr/local/bin/
FROM base AS media
RUN apt-get update && apt-get install -y --no-install-recommends libx264-164 fontconfig-config fonts-dejavu-core fonts-noto-core && rm -rf /var/lib/apt/lists/*
COPY --from=encoder /usr/local/bin/ffmpeg /usr/local/bin/ffprobe /usr/local/bin/
COPY backend backend
COPY scripts scripts
USER studio
FROM base AS app
COPY backend backend
COPY tests tests
COPY scripts scripts
USER studio
