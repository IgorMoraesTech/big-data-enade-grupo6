"""Ensaio REAL de KDC + Kafka SASL/GSSAPI no laboratório isolado.

Não testa Elasticsearch, API nem TLS. Não comprova RF22 integral.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
import uuid
from pathlib import Path

from confluent_kafka import Consumer, Producer

from app.kafka_security import kafka_client_config


def main() -> None:
    principal = os.environ["KAFKA_KERBEROS_PRINCIPAL"]
    keytab = Path(os.environ["KAFKA_KERBEROS_KEYTAB"])
    if principal != "enade-client@ENADE.TEST" or not keytab.is_file():
        raise RuntimeError("Principal ou keytab do laboratório GSSAPI inválidos")

    # Teste positivo REAL: obter e listar um ticket Kerberos no KDC.
    subprocess.run(["kinit", "-k", "-t", str(keytab), principal], check=True)
    subprocess.run(["klist", "-s"], check=True)

    # Teste negativo: a keytab existente NÃO autoriza outro principal.
    denied = subprocess.run(
        ["kinit", "-k", "-t", str(keytab), "desconhecido@ENADE.TEST"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )
    if denied.returncode == 0:
        raise AssertionError("KDC autorizou principal não existente")

    run_id = uuid.uuid4().hex[:12]
    topic = f"enade-kerberos-smoke-{run_id}"
    payload = json.dumps({"probe": run_id, "source": "synthetic-gssapi-lab"}).encode()
    errors = []
    delivered = []

    def delivery(err, msg):
        if err:
            errors.append(str(err))
        else:
            delivered.append(msg.topic())

    producer = Producer(kafka_client_config({
        "client.id": "enade-gssapi-smoke",
        "acks": "all",
        "message.timeout.ms": 45000,
    }))
    try:
        producer.produce(topic, value=payload, on_delivery=delivery)
        remaining = producer.flush(timeout=50)
        if remaining or errors or delivered != [topic]:
            raise RuntimeError(
                f"Publicação sob GSSAPI falhou; pendentes={remaining}, erros={errors}"
            )
    finally:
        producer.flush(2)

    consumer = Consumer(kafka_client_config({
        "group.id": f"enade-gssapi-smoke-{run_id}",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
        "session.timeout.ms": 10000,
    }))
    received = False
    try:
        consumer.subscribe([topic])
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            message = consumer.poll(2)
            if message is None:
                continue
            if message.error():
                raise RuntimeError(f"Erro de consumo autenticado: {message.error()}")
            if message.value() == payload:
                received = True
                break
        if not received:
            raise TimeoutError("Mensagem não foi consumida com Kerberos")
    finally:
        consumer.close()

    print(json.dumps({
        "status": "gssapi_authentication_and_kafka_roundtrip_success",
        "realm": "ENADE.TEST",
        "principal": principal,
        "broker": "kafka-lab:9092",
        "gssapi": "real_kdc_ticket_and_authenticated_kafka",
        "invalid_principal_rejected": True,
        "synthetic_messages_published_and_consumed": 1,
        "tls_enabled": False,
        "elasticsearch_kerberos_covered": False,
        "full_rf22_met": False,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
