# Build box for BrutalZero: Debian 13 on arm64, the same as the CardputerZero runs.
FROM --platform=linux/arm64 debian:trixie
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
    ca-certificates curl git g++ make cmake ninja-build pkg-config python3 python3-pil python3-lz4 ffmpeg unzip dpkg-dev \
    libsdl2-dev libopenal-dev libsndfile1-dev libmpg123-dev zlib1g-dev libbz2-dev libjpeg-dev libgl1-mesa-dev \
    && rm -rf /var/lib/apt/lists/*
