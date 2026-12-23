"""Decode the legacy MTProto secret for telEgo."""

import binascii
import re

from ansible.errors import AnsibleFilterError

_KEY_HEX = re.compile(r"^[0-9a-fA-F]{32}$")
_HOST = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?$")


def _split_secret(secret):
    """Return (key_hex, domain_hex) from an mtg-style full secret."""
    value = str(secret).strip()
    if not value:
        raise AnsibleFilterError("telego secret is empty")

    if len(value) == 32 and _KEY_HEX.fullmatch(value):
        return value.lower(), ""

    prefix = value[:2].lower()
    if prefix not in ("ee", "dd"):
        raise AnsibleFilterError(
            "telego secret must be a full ee/dd link secret or a 32-character key"
        )

    rest = value[2:]
    if not _KEY_HEX.fullmatch(rest[:32]):
        raise AnsibleFilterError(
            "telego secret has an invalid 32-character key")
    key = rest[:32].lower()
    remainder = rest[32:]
    if remainder and not re.fullmatch(r"(?:[0-9a-fA-F]{2})+", remainder):
        raise AnsibleFilterError(
            "telego secret has an invalid hex-encoded domain")
    return key, remainder.lower()


def telego_key(secret):
    """Return the 16-byte key (32 hex characters) accepted by [secrets]."""
    return _split_secret(secret)[0]


def telego_sni(secret):
    """Return the FakeTLS SNI domain embedded in an ee secret."""
    key, domain_hex = _split_secret(secret)
    if not domain_hex:
        raise AnsibleFilterError(
            "telego secret has no embedded SNI domain; expected ee+key+hex(domain)"
        )
    try:
        domain = binascii.unhexlify(domain_hex).decode("ascii").lower()
    except (binascii.Error, UnicodeDecodeError) as error:
        raise AnsibleFilterError(
            f"telego secret domain is not ASCII: {error}") from error
    if not _HOST.fullmatch(domain) or ".." in domain:
        raise AnsibleFilterError(
            f"telego secret domain is not a hostname: {domain!r}")
    return domain


class FilterModule:
    def filters(self):
        return {
            "telego_key": telego_key,
            "telego_sni": telego_sni,
        }
