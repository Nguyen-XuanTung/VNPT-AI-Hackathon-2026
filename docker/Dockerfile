# Image vòng 2 theo Submission Guide 1.0, mục 5. Dựng tại thư mục gốc của code.zip:
#   docker build --platform linux/amd64 -t bengbeng-harness:4.0.0 .
FROM --platform=linux/amd64 python:3.12-slim-bookworm
ENV PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/harness LITELLM_LOCAL_MODEL_COST_MAP=True
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements.txt && pip check
WORKDIR /harness
COPY bengbeng /harness/bengbeng
RUN chmod -R a+rX /harness
