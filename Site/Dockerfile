# ============================================================
# LTL Library Web Application — Dockerfile
#
# Build context: the WORKSPACE ROOT, parent of both:
#   - Site/
#   - LTL-Library/
#
# Build locally from the repo root:
#
#   docker build -t ltl-site -f Site/Dockerfile .
#   docker run -p 8000:8000 ltl-site
#
# On cloud platforms, the app listens on ${PORT}.
# ============================================================

FROM debian:trixie-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

# ---- System packages ----
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-pip \
        python3-venv \
        build-essential \
        curl \
        gnupg \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ---- Spot apt repository (LRE EPITA) ----
# Spot's python3-spot is installed for the system Python.
# The venv below uses --system-site-packages so it can import spot.
RUN mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://www.lre.epita.fr/repo/debian.gpg \
        -o /etc/apt/keyrings/lre-epita.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/lre-epita.gpg] http://www.lre.epita.fr/repo/debian/ stable/" \
        > /etc/apt/sources.list.d/lre-epita.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends spot python3-spot \
    && rm -rf /var/lib/apt/lists/*

# ---- Working directory ----
WORKDIR /app

# ---- Copy source ----
# IMPORTANT: Docker build context must be the repo root.
COPY LTL-Library/ ./LTL-Library/
COPY Site/ ./Site/

# ---- Create venv with system site packages so apt-installed Spot is visible ----
RUN python3 -m venv --system-site-packages /app/.venv

# ---- Upgrade Python packaging tools ----
RUN /app/.venv/bin/python -m pip install --upgrade pip setuptools wheel

# ---- Install LTL-Library ----
RUN /app/.venv/bin/pip install ./LTL-Library

# ---- Install Site dependencies ----
# Filter out editable local dependency lines, because LTL-Library was installed above.
RUN grep -v "^-e" Site/requirements.txt \
    | grep -v "^#" \
    | grep -v "^$" \
    | /app/.venv/bin/pip install -r /dev/stdin

# ---- Verify Spot is importable inside the venv ----
RUN /app/.venv/bin/python -c "import spot; print('spot works')"

# ---- Runtime ----
WORKDIR /app/Site

# Informational only. Locally we use 8000; cloud uses ${PORT}.
EXPOSE 8000

# Cloud platforms such as Render provide PORT.
# Locally, if PORT is not set, this falls back to 8000.
CMD ["/bin/sh", "-c", "/app/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
