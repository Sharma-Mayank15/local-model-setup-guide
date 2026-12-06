#!/usr/bin/env python3
"""Local Qwen dashboard: chat with Ollama + live GPU / memory stats.

Run:  python3 server.py      then open http://localhost:8765
Other devices (phone etc.) can open http://<this-mac-ip>:8765 and log in with
the password stored in .password next to this file (created on first run).
Set LOCAL_ONLY=1 to accept connections from this Mac only.
Only the Python standard library is used. The model runs on this Mac.
"""
import base64
import hmac
import secrets
import socket
import http.client
import json
import os
import re
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8765"))
OLLAMA_HOST, OLLAMA_PORT = "127.0.0.1", 11434
BIND = "127.0.0.1" if os.environ.get("LOCAL_ONLY") == "1" else "0.0.0.0"

PW_FILE = os.path.join(HERE, ".password")
if os.environ.get("DASH_PASSWORD"):
    PASSWORD = os.environ["DASH_PASSWORD"]
elif os.path.exists(PW_FILE):
    PASSWORD = open(PW_FILE).read().strip()
else:
    PASSWORD = "-".join(secrets.token_hex(2) for _ in range(3))
    with open(PW_FILE, "w") as f:
        f.write(PASSWORD + "\n")
    os.chmod(PW_FILE, 0o600)


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout
    except Exception:
        return ""


def gpu_stats():
    out = sh("ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator")

    def num(key):
        m = re.search(r'"%s"=(\d+)' % re.escape(key), out)
        return int(m.group(1)) if m else None

    return {
        "util": num("Device Utilization %"),
        "renderer": num("Renderer Utilization %"),
        "mem_in_use": num("In use system memory"),
    }


TOTAL_MEM = int(sh("sysctl", "-n", "hw.memsize").strip() or 0)


def mem_stats():
    out = sh("vm_stat")
    page = int(re.search(r"page size of (\d+)", out).group(1)) if "page size" in out else 16384

    def pages(label):
        m = re.search(r"%s:\s+(\d+)" % re.escape(label), out)
        return int(m.group(1)) if m else 0

    used = (pages("Pages active") + pages("Pages wired down")
            + pages("Pages occupied by compressor")) * page
    m = re.search(r"free percentage: (\d+)%", sh("memory_pressure"))
    return {"total": TOTAL_MEM, "used": used, "free_pct": int(m.group(1)) if m else None}


def ollama_cpu():
    """Total CPU% of all Ollama processes (100% = one full core)."""
    total = 0.0
    for line in sh("ps", "-A", "-o", "%cpu=,comm=").splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and "ollama" in parts[1].lower():
            try:
                total += float(parts[0])
            except ValueError:
                pass
    return round(total, 1)


def ollama_get(path):
    try:
        c = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=3)
        c.request("GET", path)
        return json.loads(c.getresponse().read())
    except Exception:
        return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        if self.client_address[0] in ("127.0.0.1", "::1"):
            return True  # this Mac itself never needs the password
        h = self.headers.get("Authorization", "")
        if h.startswith("Basic "):
            try:
                pw = base64.b64decode(h[6:]).decode().split(":", 1)[1]
                if hmac.compare_digest(pw, PASSWORD):
                    return True
            except Exception:
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Local Qwen"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def do_GET(self):
        if not self.authorized():
            return
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/stats":
            ps = ollama_get("/api/ps")
            self.send_json({
                "t": time.time(),
                "gpu": gpu_stats(),
                "mem": mem_stats(),
                "ollama_cpu": ollama_cpu(),
                "ollama_up": ps is not None,
                "loaded": [
                    {"name": m.get("name"), "size": m.get("size"),
                     "size_vram": m.get("size_vram"), "ctx": m.get("context_length")}
                    for m in (ps or {}).get("models", [])
                ],
            })
        elif self.path == "/models":
            tags = ollama_get("/api/tags") or {}
            self.send_json([m["name"] for m in tags.get("models", [])])
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.authorized():
            return
        if self.path != "/chat":
            return self.send_error(404)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            c = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=600)
            c.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            r = c.getresponse()
        except Exception as e:
            return self.send_json({"error": "Ollama is not running: %s" % e}, 502)
        self.send_response(r.status)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            while True:
                line = r.readline()
                if not line:
                    break
                self.wfile.write(line)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass  # user pressed Stop
        finally:
            c.close()


def addresses():
    ips = []
    for iface in ("en0", "en1"):
        ip = sh("ipconfig", "getifaddr", iface).strip()
        if ip:
            ips.append(("Wi-Fi/LAN", ip))
    # Tailscale addresses are in 100.64.0.0/10; read them from the network interfaces
    for ip in re.findall(r"inet (100\.\d+\.\d+\.\d+)", sh("ifconfig")):
        if 64 <= int(ip.split(".")[1]) <= 127:
            ips.append(("Tailscale (anywhere)", ip))
            break
    return ips


if __name__ == "__main__":
    print("Qwen dashboard  (Ctrl+C to stop)")
    print("  This Mac:              http://localhost:%d" % PORT)
    if BIND != "127.0.0.1":
        for label, ip in addresses():
            print("  %-22s http://%s:%d" % (label + ":", ip, PORT))
        print("  Other devices log in with any username + password: %s" % PASSWORD)
    ThreadingHTTPServer((BIND, PORT), Handler).serve_forever()
