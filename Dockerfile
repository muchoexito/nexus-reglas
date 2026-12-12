# Imagen de las reglas públicas de Nexus: ghcr.io/muchoexito/nexus-reglas.
# Solo el README y el paquete odoo_mcp de este repositorio (reglas y validador). verificar.sh revisa la
# imagen construida antes de publicarla.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app

WORKDIR /app
RUN pip install "pyyaml>=6,<7" && rm -rf /root/.cache \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin nexus

COPY README.md ./README.md
COPY odoo_mcp ./odoo_mcp
USER nexus

LABEL org.opencontainers.image.title="Reglas de tools Nexus" \
      org.opencontainers.image.description="Reglas públicas de Nexus para tools de consulta (Ley 21.719): formato, listas blancas y flujo del repositorio" \
      org.opencontainers.image.vendor="Systcom" \
      org.opencontainers.image.source="https://github.com/muchoexito/nexus-reglas"
ENTRYPOINT ["python", "-m", "odoo_mcp.declarativas.revision"]
CMD ["/repo"]
