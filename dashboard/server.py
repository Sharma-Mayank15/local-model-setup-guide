#!/usr/bin/env python3
"""Qwen Dashboard server: chat with your local Qwen (via Ollama), saved chats,
usage analytics and live system stats. Works on the Mac, and on your phone via
Wi-Fi or Tailscale.

Run:  python3 server.py              then open http://localhost:8765
      PORT=8766 python3 server.py    (another port)
      LOCAL_ONLY=1 python3 server.py (accept connections from this Mac only)

Other devices log in with any username + the password in .password.
Data is kept in ./data (chats/ and usage.jsonl). Python standard library only.
"""
import base64
import hmac
import http.client
import json
import os
import re
import secrets
import shutil
import statistics
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8765"))
BIND = "127.0.0.1" if os.environ.get("LOCAL_ONLY") == "1" else "0.0.0.0"
OLLAMA_HOST, OLLAMA_PORT = "127.0.0.1", 11434
DATA = os.path.join(HERE, "data")
CHATS = os.path.join(DATA, "chats")
USAGE = os.path.join(DATA, "usage.jsonl")
os.makedirs(CHATS, exist_ok=True)
LOCK = threading.Lock()

# Price used for the "money saved" estimate: Amazon Ergo on Bedrock,
# $1 per million input tokens and $3 per million output tokens.
PRICE_IN, PRICE_OUT = 1.0, 3.0

# ---------------------------------------------------------------- password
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


# ---------------------------------------------------------------- helpers
def sh(*cmd, timeout=4):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


_cache = {}


def cached(key, ttl, fn):
    now = time.time()
    hit = _cache.get(key)
    if hit and now - hit[0] < ttl:
        return hit[1]
    val = fn()
    _cache[key] = (now, val)
    return val


def ollama(method, path, body=None, timeout=5):
    try:
        c = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=timeout)
        c.request(method, path, json.dumps(body) if body is not None else None,
                  {"Content-Type": "application/json"})
        return json.loads(c.getresponse().read())
    except Exception:
        return None


NCPU = int(sh("sysctl", "-n", "hw.ncpu").strip() or 1)
TOTAL_MEM = int(sh("sysctl", "-n", "hw.memsize").strip() or 0)


# ---------------------------------------------------------------- live stats
def gpu_util():
    out = sh("ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator")

    def num(key):
        m = re.search(r'"%s"=(\d+)' % re.escape(key), out)
        return int(m.group(1)) if m else None

    return {"util": num("Device Utilization %"), "mem_in_use": num("In use system memory")}


def mem_stats():
    out = sh("vm_stat")
    m = re.search(r"page size of (\d+)", out)
    page = int(m.group(1)) if m else 16384

    def pages(label):
        m = re.search(r"%s:\s+(\d+)" % re.escape(label), out)
        return int(m.group(1)) if m else 0

    used = (pages("Pages active") + pages("Pages wired down")
            + pages("Pages occupied by compressor")) * page
    m = re.search(r"free percentage: (\d+)%", sh("memory_pressure"))
    sw = sh("sysctl", "-n", "vm.swapusage")
    st = re.search(r"total = ([\d.]+)M\s+used = ([\d.]+)M", sw)
    return {
        "total": TOTAL_MEM, "used": used,
        "free_pct": int(m.group(1)) if m else None,
        "swap_total": float(st.group(1)) * 1048576 if st else 0,
        "swap_used": float(st.group(2)) * 1048576 if st else 0,
    }


def cpu_stats():
    total = ollama_cpu = 0.0
    for line in sh("ps", "-A", "-o", "%cpu=,comm=").splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) != 2:
            continue
        try:
            v = float(parts[0])
        except ValueError:
            continue
        total += v
        if "ollama" in parts[1].lower() or "llama-server" in parts[1].lower():
            ollama_cpu += v
    return {"total": round(min(100.0, total / NCPU), 1), "ollama": round(ollama_cpu / NCPU, 1)}


def live_stats():
    ps = ollama("GET", "/api/ps", timeout=2)
    return {
        "t": time.time(),
        "gpu": gpu_util(),
        "mem": mem_stats(),
        "cpu": cpu_stats(),
        "ollama_up": ps is not None,
        "busy": ACTIVE[0] > 0,
        "loaded": [
            {"name": m.get("name"), "size": m.get("size"), "size_vram": m.get("size_vram"),
             "ctx": m.get("context_length"), "expires": m.get("expires_at")}
            for m in (ps or {}).get("models", [])
        ],
    }


# ---------------------------------------------------------------- system info
def static_specs():
    try:
        d = json.loads(sh("system_profiler", "SPHardwareDataType", "SPDisplaysDataType", "-json",
                          timeout=20))
        hw = d["SPHardwareDataType"][0]
        gpu = next((g for g in d.get("SPDisplaysDataType", []) if g.get("sppci_cores")), {})
    except Exception:
        hw, gpu = {}, {}
    procs = re.findall(r"\d+", hw.get("number_processors", ""))
    return {
        "computer_name": sh("scutil", "--get", "ComputerName").strip(),
        "model": hw.get("machine_name", "Mac"),
        "model_id": hw.get("machine_model", ""),
        "chip": hw.get("chip_type", ""),
        "cpu_cores": int(procs[0]) if procs else NCPU,
        "p_cores": int(procs[1]) if len(procs) > 1 else None,
        "e_cores": int(procs[2]) if len(procs) > 2 else None,
        "gpu_cores": int(gpu["sppci_cores"]) if gpu.get("sppci_cores", "").isdigit() else None,
        "metal": gpu.get("spdisplays_mtlgpufamilysupport", "").replace("spdisplays_", "").title(),
        "memory": TOTAL_MEM,
        "macos": sh("sw_vers", "-productVersion").strip(),
        "arch": sh("uname", "-m").strip(),
    }


SPECS = {}


def battery():
    out = sh("pmset", "-g", "batt")
    m = re.search(r"(\d+)%;\s*([^;]+);\s*([^\s]+)?", out)
    return {
        "source": "Power adapter" if "AC Power" in out else "Battery",
        "pct": int(m.group(1)) if m else None,
        "state": m.group(2).strip() if m else None,
        "remaining": m.group(3) if m and m.group(3) and ":" in m.group(3) else None,
    }


def thermal():
    out = sh("pmset", "-g", "therm")
    if "No thermal warning level has been recorded" in out or not out.strip():
        return "Normal"
    m = re.search(r"CPU_Speed_Limit\s*=\s*(\d+)", out)
    if m and int(m.group(1)) < 100:
        return "Throttled (%s%% speed)" % m.group(1)
    return "Warm"


def addresses():
    ips = {}
    for iface in ("en0", "en1"):
        ip = sh("ipconfig", "getifaddr", iface).strip()
        if ip:
            ips.setdefault("wifi", ip)
    for ip in re.findall(r"inet (100\.\d+\.\d+\.\d+)", sh("ifconfig")):
        if 64 <= int(ip.split(".")[1]) <= 127:
            ips["tailscale"] = ip
            break
    return ips


def model_details(name):
    def fetch():
        d = ollama("POST", "/api/show", {"model": name}) or {}
        info = d.get("model_info", {})
        native = next((v for k, v in info.items() if k.endswith(".context_length")), None)
        return {
            "family": d.get("details", {}).get("family"),
            "parameters": d.get("details", {}).get("parameter_size"),
            "quantization": d.get("details", {}).get("quantization_level"),
            "format": d.get("details", {}).get("format"),
            "native_context": native,
            "capabilities": d.get("capabilities", []),
        }
    return cached("show:" + name, 300, fetch)


def system_info():
    def build():
        tags = ollama("GET", "/api/tags") or {}
        ver = ollama("GET", "/api/version") or {}
        models = []
        for m in tags.get("models", []):
            det = model_details(m["name"])
            models.append({"name": m["name"], "size": m.get("size"), **det})
        du = shutil.disk_usage("/")
        boot = re.search(r"sec = (\d+)", sh("sysctl", "-n", "kern.boottime"))
        return {
            "specs": SPECS,
            "battery": battery(),
            "thermal": thermal(),
            "disk": {"total": du.total, "free": du.free},
            "uptime": int(time.time() - int(boot.group(1))) if boot else None,
            "addresses": addresses(),
            "port": PORT,
            "ollama_version": ver.get("version"),
            "models": models,
            "server_started": STARTED,
        }
    return cached("system", 15, build)


# ---------------------------------------------------------------- usage log
def record_usage(entry):
    with LOCK:
        with open(USAGE, "a") as f:
            f.write(json.dumps(entry) + "\n")


def read_usage():
    rows = []
    if os.path.exists(USAGE):
        with open(USAGE) as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    return rows


def analytics():
    rows = read_usage()
    now = time.time()
    lt = time.localtime(now)
    today0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
    day = 86400

    def summary(rs):
        speeds = [r["tps"] for r in rs if r.get("tps")]
        ttfts = [r["ttft"] for r in rs if r.get("ttft") is not None]
        tin = sum(r.get("in", 0) for r in rs)
        tout = sum(r.get("out", 0) for r in rs)
        return {
            "requests": len(rs), "in": tin, "out": tout,
            "avg_tps": round(statistics.mean(speeds), 1) if speeds else None,
            "best_tps": round(max(speeds), 1) if speeds else None,
            "median_ttft": round(statistics.median(ttfts), 2) if ttfts else None,
            "busy_seconds": round(sum(r.get("total_s", 0) for r in rs), 1),
            "saved_usd": round(tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT, 4),
        }

    days = []
    for i in range(13, -1, -1):
        start = today0 - i * day
        rs = [r for r in rows if start <= r["t"] < start + day]
        days.append({"date": time.strftime("%d %b", time.localtime(start)),
                     "dow": time.strftime("%a", time.localtime(start)),
                     "requests": len(rs), "in": sum(r.get("in", 0) for r in rs),
                     "out": sum(r.get("out", 0) for r in rs)})
    hours = [0] * 24
    hour_tokens = [0] * 24
    for r in rows:
        if r["t"] >= today0:
            h = time.localtime(r["t"]).tm_hour
            hours[h] += 1
            hour_tokens[h] += r.get("out", 0)

    def split(key):
        out = {}
        for r in rows:
            k = r.get(key) or "Unknown"
            out[k] = out.get(k, 0) + 1
        return out

    gp = [r["gpu_avg"] for r in rows if r.get("gpu_avg") is not None]
    gk = [r["gpu_peak"] for r in rows if r.get("gpu_peak") is not None]
    return {
        "all": summary(rows),
        "today": summary([r for r in rows if r["t"] >= today0]),
        "week": summary([r for r in rows if r["t"] >= today0 - 6 * day]),
        "days": days,
        "hours": hours,
        "hour_tokens": hour_tokens,
        "devices": split("device"),
        "via": split("via"),
        "thinking": {"on": sum(1 for r in rows if r.get("think")),
                     "off": sum(1 for r in rows if not r.get("think"))},
        "gpu_avg": round(statistics.mean(gp)) if gp else None,
        "gpu_peak": max(gk) if gk else None,
        "speed_series": [{"t": r["t"], "tps": r.get("tps"), "out": r.get("out")}
                         for r in rows[-40:] if r.get("tps")],
        "recent": list(reversed(rows[-30:])),
        "price": {"in": PRICE_IN, "out": PRICE_OUT},
        "first_use": rows[0]["t"] if rows else None,
        "chats": len([n for n in os.listdir(CHATS) if n.endswith(".json")]),
    }


# ---------------------------------------------------------------- chats
ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def chat_path(cid):
    if not ID_RE.match(cid or ""):
        return None
    return os.path.join(CHATS, cid + ".json")


def list_chats():
    out = []
    for n in os.listdir(CHATS):
        if not n.endswith(".json"):
            continue
        try:
            with open(os.path.join(CHATS, n)) as f:
                c = json.load(f)
        except Exception:
            continue
        msgs = c.get("messages", [])
        last = next((m["content"] for m in reversed(msgs) if m.get("role") == "assistant"), "")
        out.append({
            "id": c.get("id"), "title": c.get("title") or "New chat",
            "created": c.get("created"), "updated": c.get("updated"),
            "messages": len(msgs), "ctx_used": c.get("ctx_used", 0),
            "ctx_max": c.get("ctx_max", 16384), "model": c.get("model"),
            "pinned": bool(c.get("pinned")), "preview": last[:120],
        })
    out.sort(key=lambda c: (not c["pinned"], -(c["updated"] or 0)))
    return out


# ---------------------------------------------------------------- client info
OWN_IPS = set()


def describe_client(handler, client_w=None):
    ip = handler.client_address[0]
    ua = handler.headers.get("User-Agent", "")
    if ip in ("127.0.0.1", "::1") or ip in OWN_IPS:
        via = "This Mac"
    elif ip.startswith("100."):
        via = "Tailscale"
    else:
        via = "Wi-Fi"
    if re.search(r"iPad|Tablet", ua):
        device = "Tablet"
    elif re.search(r"Mobile|Android|iPhone", ua):
        device = "Phone"
    elif ua.startswith("curl") or "python" in ua.lower():
        device = "Script / API"
    else:
        device = "Computer"
    # Phones in "desktop site" mode send a desktop user agent: trust the screen width too
    if device == "Computer" and isinstance(client_w, (int, float)) and 0 < client_w < 820:
        device = "Phone"
    return device, via, ip


ACTIVE = [0]
STARTED = time.time()


class GpuSampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.samples, self.stop = [], threading.Event()

    def run(self):
        while not self.stop.is_set():
            u = gpu_util()["util"]
            if u is not None:
                self.samples.append(u)
            self.stop.wait(0.5)


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def authorized(self):
        if self.client_address[0] in ("127.0.0.1", "::1"):
            return True
        h = self.headers.get("Authorization", "")
        if h.startswith("Basic "):
            try:
                pw = base64.b64decode(h[6:]).decode().split(":", 1)[1]
                if hmac.compare_digest(pw, PASSWORD):
                    return True
            except Exception:
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Qwen Dashboard"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_body(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        return self.rfile.read(n) if n else b""

    # ---- GET
    def do_GET(self):
        if not self.authorized():
            return
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/stats":
            self.send_json(cached("live", 0.8, live_stats))
        elif path == "/system":
            self.send_json(system_info())
        elif path == "/analytics":
            self.send_json(analytics())
        elif path == "/models":
            tags = ollama("GET", "/api/tags") or {}
            self.send_json([m["name"] for m in tags.get("models", [])])
        elif path == "/chats":
            self.send_json(list_chats())
        elif path.startswith("/chats/"):
            p = chat_path(path[7:])
            if not p or not os.path.exists(p):
                return self.send_json({"error": "not found"}, 404)
            with open(p) as f:
                self.send_json(json.load(f))
        elif path == "/health":
            self.send_json({"ok": True, "ollama": ollama("GET", "/api/version", timeout=2)})
        else:
            self.send_json({"error": "not found"}, 404)

    # ---- PUT (save chat)
    def do_PUT(self):
        if not self.authorized():
            return
        if not self.path.startswith("/chats/"):
            return self.send_json({"error": "not found"}, 404)
        cid = self.path[7:]
        p = chat_path(cid)
        if not p:
            return self.send_json({"error": "bad id"}, 400)
        try:
            c = json.loads(self.read_body())
        except ValueError:
            return self.send_json({"error": "bad json"}, 400)
        c["id"] = cid
        c["updated"] = time.time()
        c.setdefault("created", c["updated"])
        with LOCK:
            tmp = p + ".tmp"
            with open(tmp, "w") as f:
                json.dump(c, f)
            os.replace(tmp, p)
        self.send_json({"ok": True, "id": cid})

    # ---- DELETE
    def do_DELETE(self):
        if not self.authorized():
            return
        if self.path.startswith("/chats/"):
            p = chat_path(self.path[7:])
            if p and os.path.exists(p):
                os.remove(p)
            return self.send_json({"ok": True})
        if self.path == "/analytics":
            with LOCK:
                if os.path.exists(USAGE):
                    os.replace(USAGE, USAGE + ".cleared-%d" % int(time.time()))
            return self.send_json({"ok": True})
        self.send_json({"error": "not found"}, 404)

    # ---- POST (chat stream)
    def do_POST(self):
        if not self.authorized():
            return
        if self.path != "/chat":
            return self.send_json({"error": "not found"}, 404)
        raw = self.read_body()
        try:
            req = json.loads(raw)
        except ValueError:
            return self.send_json({"error": "bad json"}, 400)
        chat_id = req.pop("chat_id", None)
        device, via, ip = describe_client(self, req.pop("client_w", None))
        t0 = time.time()
        try:
            c = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=900)
            c.request("POST", "/api/chat", json.dumps(req), {"Content-Type": "application/json"})
            r = c.getresponse()
        except Exception as e:
            return self.send_json({"error": "Ollama is not running (%s)" % e}, 502)

        self.send_response(r.status)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()

        ACTIVE[0] += 1
        sampler = GpuSampler()
        sampler.start()
        first = None
        chunks = 0
        final = None
        stopped = False
        try:
            while True:
                line = r.readline()
                if not line:
                    break
                try:
                    j = json.loads(line)
                    msg = j.get("message") or {}
                    if msg.get("content") or msg.get("thinking"):
                        chunks += 1
                        if first is None:
                            first = time.time() - t0
                    if j.get("done"):
                        final = j
                except ValueError:
                    pass
                self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line))
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            stopped = True
        finally:
            c.close()
            sampler.stop.set()
            ACTIVE[0] -= 1
            s = sampler.samples
            entry = {
                "t": t0, "model": req.get("model"), "think": bool(req.get("think")),
                "device": device, "via": via, "ip": ip, "chat": chat_id,
                "ttft": round(first, 2) if first is not None else None,
                "total_s": round(time.time() - t0, 2), "stopped": stopped or final is None,
                "gpu_avg": round(sum(s) / len(s)) if s else None,
                "gpu_peak": max(s) if s else None,
                "ctx": (req.get("options") or {}).get("num_ctx"),
            }
            if final and final.get("eval_count"):
                entry["in"] = final.get("prompt_eval_count", 0)
                entry["out"] = final["eval_count"]
                entry["tps"] = round(final["eval_count"] / (final["eval_duration"] / 1e9), 1)
            else:
                entry["in"], entry["out"] = 0, chunks
            if entry["out"]:
                record_usage(entry)


def main():
    global SPECS
    SPECS = static_specs()
    ips = addresses()
    OWN_IPS.update(ips.values())
    print("Qwen Dashboard  (Ctrl+C to stop)")
    print("  This Mac:              http://localhost:%d" % PORT)
    if BIND != "127.0.0.1":
        if "wifi" in ips:
            print("  Wi-Fi:                 http://%s:%d" % (ips["wifi"], PORT))
        if "tailscale" in ips:
            print("  Tailscale (anywhere):  http://%s:%d" % (ips["tailscale"], PORT))
        print("  Other devices: any username + the password in .password")
    ThreadingHTTPServer((BIND, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
