#!/bin/sh
set -eu
umask 077

# Somente no laboratório privado. NÃO há senha ou keytab versionada.
install -d -m 0700 /var/lib/krb5kdc
install -d -m 0711 /out/broker /out/client

if [ ! -s /var/lib/krb5kdc/principal ]; then
    master="$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')"
    kdb5_util create -r ENADE.TEST -s -P "$master"
    unset master
fi

if ! kadmin.local -q "getprinc kafka/kafka-lab@ENADE.TEST" 2>&1 | grep -q 'Principal: kafka/kafka-lab@ENADE.TEST'; then
    kadmin.local -q "addprinc -randkey kafka/kafka-lab@ENADE.TEST"
fi
if ! kadmin.local -q "getprinc enade-client@ENADE.TEST" 2>&1 | grep -q 'Principal: enade-client@ENADE.TEST'; then
    kadmin.local -q "addprinc -randkey enade-client@ENADE.TEST"
fi

# Keytabs separados: o broker não recebe a chave do cliente e vice-versa.
if [ ! -s /out/broker/kafka.keytab ]; then
    kadmin.local -q "ktadd -norandkey -k /out/broker/kafka.keytab kafka/kafka-lab@ENADE.TEST"
fi
if [ ! -s /out/client/client.keytab ]; then
    kadmin.local -q "ktadd -norandkey -k /out/client/client.keytab enade-client@ENADE.TEST"
fi
chown 1000:0 /out/broker/kafka.keytab
chmod 0400 /out/broker/kafka.keytab
chown 0:0 /out/client/client.keytab
chmod 0400 /out/client/client.keytab
chmod 0711 /out/broker /out/client

exec /usr/sbin/krb5kdc -n
