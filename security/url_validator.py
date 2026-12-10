import ipaddress, re
from urllib.parse import urlparse

ALLOWED_PORTS = {("http", 80), ("https", 443)}

def is_public_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
        if isinstance(address, ipaddress.IPv6Address):
            if address.ipv4_mapped is not None:
                address = address.ipv4_mapped
            if any(address in ipaddress.ip_network(n) for n in ("64:ff9b::/96", "64:ff9b:1::/48")):
                return False
        return bool(address.is_global and not address.is_private and not address.is_loopback and not address.is_link_local and not address.is_multicast and not address.is_reserved and not address.is_unspecified)
    except ValueError:
        return False

def validate_url(url: str) -> tuple[bool, str]:
    if not isinstance(url, str) or not url:
        return False, "Invalid URL: URL must be a non-empty string."
    if any(c.isspace() for c in url) or "\\" in url:
        return False, "Invalid URL: Whitespace and backslashes are not allowed."
    try:
        parsed=urlparse(url)
        scheme=parsed.scheme.lower()
        if scheme not in ("http", "https"): return False, "Invalid scheme: Only HTTP and HTTPS are allowed."
        if not parsed.hostname: return False, "Invalid URL: Missing hostname."
        if parsed.username is not None or parsed.password is not None: return False, "Invalid URL: Embedded credentials are not allowed."
        port=parsed.port or (443 if scheme=="https" else 80)
        if (scheme,port) not in ALLOWED_PORTS: return False, "Blocked port: Only HTTP 80 and HTTPS 443 are allowed."
        host=parsed.hostname.rstrip(".").lower()
        if not host or "%" in host: return False, "Invalid hostname."
        try: ipaddress.ip_address(host)
        except ValueError:
            ascii_host=host.encode("idna").decode("ascii")
            if len(ascii_host)>253: return False, "Invalid hostname: Hostname is too long."
            pattern = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$",re.I)
            if any(not pattern.fullmatch(label) for label in ascii_host.split(".")): return False, "Invalid hostname: Invalid DNS label."
            if ascii_host in {"localhost","metadata.google.internal"} or ascii_host.endswith((".localhost",".local",".internal",".test",".invalid",".example")): return False, "Blocked hostname: Local or reserved domain."
        else:
            if not is_public_ip(host): return False, "Blocked destination: IP address is not globally routable."
        return True,"OK"
    except ValueError as exc: return False,f"Invalid URL or port: {exc}"
    except Exception as exc: return False,f"URL validation error: {exc}"
