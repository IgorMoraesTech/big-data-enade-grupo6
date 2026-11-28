"""Opções de segurança Kafka centralizadas para produtor e consumidor.

Configuração padrão: PLAINTEXT apenas para o laboratório Docker privado.
SASL/GSSAPI requer broker Kerberos previamente configurado e keytab local.
"""
from __future__ import annotations

import os
from pathlib import Path

SECURITY_PROTOCOLS = {"PLAINTEXT", "SSL", "SASL_PLAINTEXT", "SASL_SSL"}


def kafka_client_config(extra: dict | None = None, *, environ=None) -> dict:
    env = os.environ if environ is None else environ
    protocol = env.get("KAFKA_SECURITY_PROTOCOL", "PLAINTEXT").strip().upper()
    if protocol not in SECURITY_PROTOCOLS:
        raise ValueError(f"Protocolo Kafka inválido: {protocol}")

    config = {
        "bootstrap.servers": env.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
    }
    if protocol != "PLAINTEXT":
        config["security.protocol"] = protocol
    if protocol in ("SSL", "SASL_SSL"):
        ca = env.get("KAFKA_SSL_CA_LOCATION", "").strip()
        if ca:
            if not Path(ca).is_file():
                raise ValueError("KAFKA_SSL_CA_LOCATION não aponta para arquivo existente")
            config["ssl.ca.location"] = ca
    if protocol.startswith("SASL_"):
        mechanism = env.get("KAFKA_SASL_MECHANISM", "GSSAPI").strip().upper()
        if mechanism != "GSSAPI":
            raise ValueError("Somente SASL/GSSAPI (Kerberos) é suportado neste laboratório")
        service = env.get("KAFKA_KERBEROS_SERVICE_NAME", "kafka").strip()
        principal = env.get("KAFKA_KERBEROS_PRINCIPAL", "").strip()
        keytab = env.get("KAFKA_KERBEROS_KEYTAB", "").strip()
        if not service or not principal or not keytab:
            raise ValueError("Kerberos exige service name, principal e keytab explícitos")
        if not Path(keytab).is_file():
            raise ValueError("Keytab Kerberos não encontrado no caminho configurado")
        config.update({
            "sasl.mechanism": mechanism,
            "sasl.kerberos.service.name": service,
            "sasl.kerberos.principal": principal,
            "sasl.kerberos.keytab": keytab,
        })
        kinit = env.get("KAFKA_KERBEROS_KINIT_CMD", "").strip()
        if kinit:
            config["sasl.kerberos.kinit.cmd"] = kinit
    if extra:
        forbidden = {"bootstrap.servers", "security.protocol", "sasl.mechanism",
                     "sasl.kerberos.service.name", "sasl.kerberos.principal",
                     "sasl.kerberos.keytab"}
        if forbidden.intersection(extra):
            raise ValueError("Não sobrescrever configuração de segurança com argumentos extras")
        config.update(extra)
    return config
