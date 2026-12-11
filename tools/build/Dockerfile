FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc-aarch64-linux-gnu libc6-dev-arm64-cross gcc make bc bison flex libssl-dev libelf-dev \
    cpio kmod python3 git ca-certificates curl xz-utils zstd \
    device-tree-compiler u-boot-tools mmdebstrap arch-test e2fsprogs dosfstools \
    mtools fdisk qemu-user-static ansible-core && rm -rf /var/lib/apt/lists/*
WORKDIR /work
