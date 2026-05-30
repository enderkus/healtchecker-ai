"""TLS/SSL certificate collector (self-signed, expiry, local services)."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor

# Scan typical server-certificate locations, but skip the system trust store
# (CA bundles there are root CAs and would flood the results).
_CERT_DIRS = (
    "/etc/ssl /etc/pki/tls /etc/letsencrypt /etc/nginx /etc/apache2 "
    "/etc/httpd /etc/haproxy /etc/dovecot /etc/postfix /etc/pki/httpd"
)
_EXCLUDE = r"/etc/ssl/certs/|ca-certificates|ca-trust|/usr/share/"

# Common local TLS ports to probe if a service is listening on them.
_TLS_PORTS = "443 8443 9443 636 989 990 993 995 465 5671 6443 8883"


@register
class CertificatesCollector(Collector):
    name = "certificates"
    category = "Certificates"
    title = "TLS/SSL Certificates"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "openssl availability",
                        "openssl version 2>/dev/null || echo 'openssl not present'"),
            self._check(executor, "Local certificate files (self-signed & expiry)",
                        _scan_files_cmd(), timeout=90),
            self._check(executor, "Certificates expiring within 30 days",
                        _expiring_cmd(), timeout=90),
            self._check(executor, "Certificates served on local TLS ports",
                        _local_ports_cmd(), timeout=90),
            self._check(executor, "Let's Encrypt certificates",
                        "command -v certbot >/dev/null && certbot certificates 2>/dev/null "
                        "| grep -E 'Certificate Name|Domains|Expiry' "
                        "|| echo 'certbot not present'", timeout=45),
        ]
        return r


def _scan_files_cmd() -> str:
    return (
        "command -v openssl >/dev/null || { echo 'openssl not present'; exit 0; }; "
        f"files=$(find {_CERT_DIRS} -type f 2>/dev/null "
        f"| grep -iE '\\.(crt|pem|cer)$' | grep -vE '{_EXCLUDE}' | sort -u | head -n 40); "
        "[ -z \"$files\" ] && { echo 'no certificate files found'; exit 0; }; "
        "for f in $files; do "
        "sub=$(openssl x509 -noout -subject -in \"$f\" 2>/dev/null | sed 's/^subject= *//'); "
        "[ -z \"$sub\" ] && continue; "
        "iss=$(openssl x509 -noout -issuer -in \"$f\" 2>/dev/null | sed 's/^issuer= *//'); "
        "end=$(openssl x509 -noout -enddate -in \"$f\" 2>/dev/null | sed 's/^notAfter=//'); "
        "if [ \"$sub\" = \"$iss\" ]; then sgn='SELF-SIGNED'; else sgn='CA-signed'; fi; "
        "if openssl x509 -checkend 0 -noout -in \"$f\" >/dev/null 2>&1; then st='valid'; else st='EXPIRED'; fi; "
        "echo \"$f | $sgn | $st | expires: $end | subject: $sub\"; "
        "done"
    )


def _expiring_cmd() -> str:
    return (
        "command -v openssl >/dev/null || { echo 'openssl not present'; exit 0; }; "
        f"files=$(find {_CERT_DIRS} -type f 2>/dev/null "
        f"| grep -iE '\\.(crt|pem|cer)$' | grep -vE '{_EXCLUDE}' | sort -u | head -n 40); "
        "found=0; "
        "for f in $files; do "
        "openssl x509 -noout -in \"$f\" >/dev/null 2>&1 || continue; "
        "if openssl x509 -checkend 0 -noout -in \"$f\" >/dev/null 2>&1 && "
        "! openssl x509 -checkend 2592000 -noout -in \"$f\" >/dev/null 2>&1; then "
        "end=$(openssl x509 -noout -enddate -in \"$f\" 2>/dev/null | sed 's/^notAfter=//'); "
        "echo \"$f | expires: $end\"; found=1; fi; "
        "done; "
        "[ \"$found\" = 0 ] && echo 'no certificates expiring within 30 days'"
    )


def _local_ports_cmd() -> str:
    return (
        "command -v openssl >/dev/null || { echo 'openssl not present'; exit 0; }; "
        "found=0; "
        f"for p in {_TLS_PORTS}; do "
        "if ss -ltnH 2>/dev/null | grep -qE \":$p \"; then "
        "info=$(echo | timeout 5 openssl s_client -connect 127.0.0.1:$p 2>/dev/null "
        "| openssl x509 -noout -subject -issuer -enddate 2>/dev/null); "
        "[ -z \"$info\" ] && continue; "
        "sub=$(echo \"$info\" | sed -n 's/^subject= *//p'); "
        "iss=$(echo \"$info\" | sed -n 's/^issuer= *//p'); "
        "end=$(echo \"$info\" | sed -n 's/^notAfter=//p'); "
        "if [ \"$sub\" = \"$iss\" ]; then sgn='SELF-SIGNED'; else sgn='CA-signed'; fi; "
        "echo \"port $p | $sgn | expires: $end | subject: $sub\"; found=1; "
        "fi; done; "
        "[ \"$found\" = 0 ] && echo 'no TLS service detected on common local ports'"
    )
