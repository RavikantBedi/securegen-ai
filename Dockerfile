FROM python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS base
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY backend/requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && useradd -m -u 10001 studio
FROM python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS encoder
# Build just the local PNG and RGB frame -> H.264 paths from signed Debian source packages.
RUN sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y --no-install-recommends build-essential nasm pkg-config libx264-dev zlib1g-dev && \
    cd /tmp && apt-get source ffmpeg && cd ffmpeg-*/ && \
    ./configure --disable-autodetect --disable-everything --disable-debug --disable-doc \
      --disable-network --disable-ffplay --enable-gpl --enable-libx264 --enable-zlib \
      --enable-protocol=file,pipe --enable-demuxer=image2,mov,rawvideo --enable-muxer=mp4,null \
      --enable-decoder=png,h264,rawvideo --enable-encoder=libx264,wrapped_avframe --enable-parser=png,h264 \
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
