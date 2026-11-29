FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends krb5-kdc krb5-admin-server krb5-user \
    && rm -rf /var/lib/apt/lists/*
COPY infra/kerberos-lab/krb5.conf /etc/krb5.conf
COPY infra/kerberos-lab/kdc.conf /etc/krb5kdc/kdc.conf
COPY infra/kerberos-lab/init-kdc.sh /usr/local/bin/init-kdc
RUN chmod 0755 /usr/local/bin/init-kdc
ENTRYPOINT ["/usr/local/bin/init-kdc"]
