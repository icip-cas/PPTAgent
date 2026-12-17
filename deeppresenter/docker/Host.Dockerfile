FROM node:lts-bookworm-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install ca-certificates first to avoid GPG signature issues, then other packages
RUN apt-get update && \
    apt-get install -y --fix-missing --no-install-recommends ca-certificates && \
    update-ca-certificates && \
    apt-get install -y --no-install-recommends git bash curl wget unzip ripgrep vim sudo g++ locales

SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN sed -i '/en_US.UTF-8/s/^# //g' /etc/locale.gen && locale-gen

# Install Chromium and dependencies

RUN apt-get update && apt-get install -y --fix-missing --no-install-recommends \
        chromium \
        fonts-liberation \
        libappindicator3-1 \
        libasound2 \
        libatk-bridge2.0-0 \
        libatk1.0-0 \
        libcups2 \
        libdbus-1-3 \
        libdrm2 \
        libgbm1 \
        libgtk-3-0 \
        libnspr4 \
        libnss3 \
        libx11-xcb1 \
        libxcomposite1 \
        libxdamage1 \
        libxrandr2 \
        xdg-utils \
        fonts-dejavu \
        fonts-noto \
        fonts-noto-cjk \
        fonts-noto-cjk-extra \
        fonts-noto-color-emoji \
        fonts-freefont-ttf \
        fonts-urw-base35 \
        fonts-roboto \
        fonts-wqy-zenhei \
        fonts-wqy-microhei \
        fonts-arphic-ukai \
        fonts-arphic-uming \
        fonts-ipafont \
        fonts-ipaexfont \
        fonts-comic-neue \
        imagemagick

WORKDIR /usr/src/pptagent

COPY . .

RUN npm install --prefix deeppresenter/html2pptx --ignore-scripts && \
    npm install --prefix /home/node/.cache/deeppresenter/html2pptx fast-glob minimist pptxgenjs playwright sharp

# Set environment variables
ENV PATH="/opt/.venv/bin:${PATH}" \
    DEEPPRESENTER_CHROMIUM=/usr/bin/chromium \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_INSTALL_DIR="/opt/python" \
    VIRTUAL_ENV="/opt/.venv" \
    DEEPPRESENTER_WORKSPACE_BASE="/opt/workspace"

# Keep the interpreter outside root's home so the node user can run the venv.
# Python 3.12 has wheels for the project's NumPy 1.x constraint.
RUN uv venv --python 3.12 $VIRTUAL_ENV && \
    uv pip install -e .

# Install PDF conversion tools and the Docker client.
RUN apt install -y poppler-utils
RUN apt install -y docker.io

RUN fc-cache -f

RUN mkdir -p /opt/workspace && chown -R node:node /opt/workspace /home/node/.cache deeppresenter
USER node
RUN test -x "$DEEPPRESENTER_CHROMIUM"
RUN modelscope download --model forceless/fasttext-language-id

CMD ["bash", "-c", "umask 077 && python webui.py 0.0.0.0"]
