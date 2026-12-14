"""Generate a local CA and server certificate for HTTPS phone testing.

An iPhone only exposes the camera (getUserMedia) on a secure origin with a
certificate it trusts. A plain self-signed leaf certificate is not enough:
iOS requires the signing root to be installed as a profile and enabled in
Certificate Trust Settings.

This module creates, under ``certs/``:

  forma-ca.pem / forma-ca.crt   root CA to install on the phone (public)
  forma-ca-key.pem              CA private key (never shipped)
  forma-cert.pem / forma-key.pem  server certificate and key for uvicorn

The CA and server certificate have the CA/basic constraints and validity that
iOS expects (RSA 2048, <= 825 days). The private keys stay on this machine.
"""

from __future__ import annotations

import datetime as dt
import ipaddress
import socket
from pathlib import Path

# Files written into the cert directory.
CA_CERT = "forma-ca.pem"
CA_CERT_CRT = "forma-ca.crt"
CA_KEY = "forma-ca-key.pem"
SERVER_CERT = "forma-cert.pem"
SERVER_KEY = "forma-key.pem"


def lan_addresses() -> list[str]:
    """Best-effort list of this machine's non-loopback IPv4 addresses."""
    addresses: list[str] = []
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.settimeout(0.3)
        probe.connect(("8.8.8.8", 80))
        addresses.append(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass
    try:
        for address in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not address.startswith("127.") and address not in addresses:
                addresses.append(address)
    except OSError:
        pass
    return addresses


def ensure_certs(cert_dir: str | Path, *, days: int = 825, force: bool = False) -> dict[str, Path]:
    """Create the CA and server certificate if they are missing."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    cert_dir = Path(cert_dir)
    paths = {
        "ca_cert": cert_dir / CA_CERT,
        "ca_crt": cert_dir / CA_CERT_CRT,
        "ca_key": cert_dir / CA_KEY,
        "server_cert": cert_dir / SERVER_CERT,
        "server_key": cert_dir / SERVER_KEY,
    }
    if all(path.is_file() for path in paths.values()) and not force:
        return paths

    cert_dir.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    # iOS rejects TLS certificates whose NotBefore..NotAfter span exceeds 825
    # days, so derive NotAfter from NotBefore to keep the exact span.
    not_before = now - dt.timedelta(days=1)
    not_after = not_before + dt.timedelta(days=days)

    def _pem_key(key) -> bytes:
        return key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )

    # ---- root CA (installed and trusted on the phone) ----
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "FORMA local CA"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "G12 FORMA"),
        ]
    )
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=False,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    # ---- server certificate (signed by the CA) ----
    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "FORMA local"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "G12 FORMA"),
        ]
    )
    san: list[x509.GeneralName] = [x509.DNSName("localhost")]
    try:
        hostname = socket.gethostname()
        if hostname:
            san.append(x509.DNSName(hostname))
    except OSError:
        pass
    for value in sorted({"127.0.0.1", "::1", *lan_addresses()}):
        try:
            san.append(x509.IPAddress(ipaddress.ip_address(value)))
        except ValueError:
            continue

    server_cert = (
        x509.CertificateBuilder()
        .subject_name(server_name)
        .issuer_name(ca_name)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False
        )
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    paths["ca_key"].write_bytes(_pem_key(ca_key))
    paths["ca_cert"].write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    # iOS installs .crt/.cer; PEM content with a .crt name is accepted.
    paths["ca_crt"].write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    paths["server_key"].write_bytes(_pem_key(server_key))
    paths["server_cert"].write_bytes(server_cert.public_bytes(serialization.Encoding.PEM))
    return paths


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    written = ensure_certs(root / "certs")
    for name, path in written.items():
        print(f"{name}: {path}")
