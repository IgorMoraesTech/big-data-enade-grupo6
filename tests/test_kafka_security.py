"""Testes de configuração SASL/GSSAPI, sem simular handshake Kerberos real."""
import pytest

from app.kafka_security import kafka_client_config


def test_default_lab_remains_plaintext():
    result = kafka_client_config({"acks": "all"}, environ={})
    assert result == {"bootstrap.servers": "localhost:9092", "acks": "all"}


def test_tls_without_sasl(tmp_path):
    ca = tmp_path / "ca.pem"
    ca.write_text("test ca")
    result = kafka_client_config(environ={
        "KAFKA_SECURITY_PROTOCOL": "SSL",
        "KAFKA_SSL_CA_LOCATION": str(ca),
        "KAFKA_BOOTSTRAP_SERVERS": "broker:9093",
    })
    assert result["security.protocol"] == "SSL"
    assert result["ssl.ca.location"] == str(ca)
    assert "sasl.mechanism" not in result


def test_gssapi_requires_existing_keytab(tmp_path):
    keytab = tmp_path / "client.keytab"
    env = {
        "KAFKA_SECURITY_PROTOCOL": "SASL_SSL",
        "KAFKA_KERBEROS_PRINCIPAL": "enade-indexer@ENADE.LOCAL",
        "KAFKA_KERBEROS_KEYTAB": str(keytab),
        "KAFKA_KERBEROS_SERVICE_NAME": "kafka",
    }
    with pytest.raises(ValueError, match="Keytab"):
        kafka_client_config(environ=env)
    keytab.write_bytes(b"fixture not a valid keytab")
    result = kafka_client_config(environ=env)
    assert result["security.protocol"] == "SASL_SSL"
    assert result["sasl.mechanism"] == "GSSAPI"
    assert result["sasl.kerberos.keytab"] == str(keytab)
    assert result["sasl.kerberos.principal"] == "enade-indexer@ENADE.LOCAL"


@pytest.mark.parametrize("protocol", ["SASL_SSL", "SASL_PLAINTEXT"])
def test_gssapi_fails_closed_without_principal(protocol):
    with pytest.raises(ValueError, match="Kerberos exige"):
        kafka_client_config(environ={"KAFKA_SECURITY_PROTOCOL": protocol})


def test_rejects_unsupported_mechanisms(tmp_path):
    path = tmp_path / "secret.keytab"
    path.write_bytes(b"fake")
    with pytest.raises(ValueError, match="GSSAPI"):
        kafka_client_config(environ={
            "KAFKA_SECURITY_PROTOCOL": "SASL_SSL",
            "KAFKA_SASL_MECHANISM": "PLAIN",
            "KAFKA_KERBEROS_PRINCIPAL": "student@ENADE.LOCAL",
            "KAFKA_KERBEROS_KEYTAB": str(path),
        })


def test_rejects_overrides_of_security_parameters():
    with pytest.raises(ValueError, match="sobrescrever"):
        kafka_client_config({"security.protocol": "PLAINTEXT"},
                            environ={"KAFKA_SECURITY_PROTOCOL": "SSL"})


def test_invalid_protocol_is_not_silently_downgraded():
    with pytest.raises(ValueError, match="Protocolo"):
        kafka_client_config(environ={"KAFKA_SECURITY_PROTOCOL": "UNSECURED"})


def test_command_option_is_forwarded_without_exposing_secrets(tmp_path):
    path = tmp_path / "client.keytab"
    path.write_bytes(b"test")
    result = kafka_client_config({"acks": "all"}, environ={
        "KAFKA_SECURITY_PROTOCOL": "SASL_PLAINTEXT",
        "KAFKA_KERBEROS_PRINCIPAL": "producer@ENADE.LOCAL",
        "KAFKA_KERBEROS_KEYTAB": str(path),
        "KAFKA_KERBEROS_KINIT_CMD": "kinit -kt %{sasl.kerberos.keytab} %{sasl.kerberos.principal}",
    })
    assert result["sasl.kerberos.kinit.cmd"].startswith("kinit -kt")
    assert result["acks"] == "all"
