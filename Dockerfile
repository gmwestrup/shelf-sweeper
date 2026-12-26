# Shelf Sweeper - web version
FROM python:3.12-slim

LABEL org.opencontainers.image.title="Shelf Sweeper" \
      org.opencontainers.image.description="Sort messy audiobook and ebook folders into Author / Series / Title for Audiobookshelf and Calibre" \
      org.opencontainers.image.source="https://github.com/gmwestrup/shelf-sweeper" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8066 \
    SOURCE_ROOT=/library \
    DEST_ROOT=/clean \
    CONFIG_DIR=/config \
    PUID=0 \
    PGID=0 \
    UMASK=002

WORKDIR /app
COPY requirements-web.txt .
RUN pip install -r requirements-web.txt

COPY shelf_sweeper.pyw shelf_sweeper_web.py docker-entrypoint.sh ./
COPY web/ web/
COPY assets/ assets/
RUN chmod +x docker-entrypoint.sh && mkdir -p /library /clean /config

EXPOSE 8066
VOLUME ["/config"]
HEALTHCHECK --interval=60s --timeout=5s --start-period=20s \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('PORT','8066'), timeout=4)" || exit 1

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["python", "/app/shelf_sweeper_web.py"]
