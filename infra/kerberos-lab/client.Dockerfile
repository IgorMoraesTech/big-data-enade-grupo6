# Debian builds librdkafka against system libsasl2, including Kerberos/GSSAPI.
# Upstream prebuilt pip wheels exclude GSSAPI; use the distro-linked package.
FROM debian:trixie-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-confluent-kafka krb5-user libsasl2-modules-gssapi-mit \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY app/__init__.py app/kafka_security.py ./app/
COPY scripts/__init__.py scripts/smoke_kerberos_gssapi.py ./scripts/
ENV PYTHONPATH=/app
CMD ["python3", "-m", "scripts.smoke_kerberos_gssapi"]
