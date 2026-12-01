"""Device detection — parse user-agent for device info."""

import re


def detect_device(user_agent: str) -> str:
    ua = user_agent.lower()
    if "mobile" in ua or "iphone" in ua or "android" in ua:
        if "iphone" in ua:
            return "iPhone"
        if "ipad" in ua:
            return "iPad"
        if "android" in ua:
            match = re.search(r"android\s+([\d.]+)", ua)
            ver = match.group(1) if match else ""
            return f"Android {ver}".strip()
        return "Mobile"
    if "tablet" in ua or "ipad" in ua:
        return "Tablet"
    if "windows" in ua:
        match = re.search(r"windows\s+nt\s+([\d.]+)", ua)
        ver = match.group(1) if match else ""
        return f"Windows {ver}".strip()
    if "macintosh" in ua or "mac os" in ua:
        match = re.search(r"mac\s+os\s+x\s+([\d_]+)", ua)
        ver = match.group(1).replace("_", ".") if match else ""
        return f"macOS {ver}".strip()
    if "linux" in ua:
        return "Linux"
    return "Unknown"
