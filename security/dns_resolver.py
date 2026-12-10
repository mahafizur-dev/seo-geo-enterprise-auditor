import asyncio, ipaddress, socket
from typing import Any
import aiohttp
from aiohttp.abc import AbstractResolver
from .url_validator import is_public_ip

class SafePublicResolver(AbstractResolver):
    """Connection-time DNS validation; fails closed on mixed public/private answers."""
    async def resolve(self, host: str, port: int = 0, family: int = socket.AF_INET) -> list[dict[str, Any]]:
        try:
            try: literal=ipaddress.ip_address(host)
            except ValueError: literal=None
            if literal is not None:
                if not is_public_ip(str(literal)): raise OSError("Blocked non-public IP destination.")
                return [{"hostname":host,"host":str(literal),"port":port,"family":socket.AF_INET6 if literal.version==6 else socket.AF_INET,"proto":0,"flags":socket.AI_NUMERICHOST}]
            loop=asyncio.get_running_loop()
            results=await loop.getaddrinfo(host,port,family=family,type=socket.SOCK_STREAM,proto=socket.IPPROTO_TCP)
            if not results: raise OSError("DNS returned no usable addresses.")
            resolved=[]; seen=set()
            for fam,_,proto,_,sockaddr in results:
                ip=sockaddr[0]
                if not is_public_ip(ip): raise OSError(f"Blocked DNS answer: {host} resolved to non-public IP {ip}.")
                if (ip,fam) not in seen:
                    seen.add((ip,fam)); resolved.append({"hostname":host,"host":ip,"port":port,"family":fam,"proto":proto,"flags":socket.AI_NUMERICHOST})
            if not resolved: raise OSError("DNS returned no permitted public addresses.")
            return resolved
        except OSError: raise
        except Exception as exc: raise OSError(f"Safe DNS resolution failed: {exc}") from exc
    async def close(self) -> None: return None
