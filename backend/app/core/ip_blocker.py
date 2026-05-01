import time

blocked_ips: dict[str, float] = {}
BLOCK_DURATION = 300  # Block for 5 minutes

def block_ip(ip: str) -> None:
    blocked_ips[ip] = time.time() + BLOCK_DURATION


def is_ip_blocked(ip: str) -> bool:
    blocked_until = blocked_ips.get(ip)

    if blocked_until is None:
        return False
    
    if time.time() > blocked_until:
        del blocked_ips[ip]
        return False 
    
    return True