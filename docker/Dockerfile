FROM --platform=linux/amd64 python:3.12-slim-bookworm

ENV PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/harness \
    LITELLM_LOCAL_MODEL_COST_MAP=True

WORKDIR /harness

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && pip check && rm -f /tmp/requirements.txt

COPY bengbeng /harness/bengbeng
RUN chmod -R a+rX /harness
