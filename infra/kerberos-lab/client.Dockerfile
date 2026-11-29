FROM python:3.12-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends krb5-user libsasl2-modules-gssapi-mit \
    && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir 'confluent-kafka>=2.5,<3' 
WORKDIR /app
COPY app/__init__.py app/kafka_security.py ./app/
COPY scripts/__init__.py scripts/smoke_kerberos_gssapi.py ./scripts/
ENV PYTHONPATH=/app
CMD ["python", "-m", "scripts.smoke_kerberos_gssapi"]
