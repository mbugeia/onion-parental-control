FROM debian:12-slim
RUN dpkg --add-architecture armhf && apt-get update -qq && apt-get install -y -qq --no-install-recommends \
    qemu-user-static libc6:armhf libgcc-s1:armhf libstdc++6:armhf zlib1g:armhf && rm -rf /var/lib/apt/lists/*
