"""Small system-info helpers used by deck.py."""
import socket, subprocess, time

import psutil

NOWIN = 0x08000000  # CREATE_NO_WINDOW


def num(x):
    return f"{x:.0f}" if x >= 10 else f"{x:.1f}"


def gpu():
    """(utilisation %, temperature C) from nvidia-smi, or ('--', '--')."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3,
                             creationflags=NOWIN).stdout.strip().split(",")
        return "%.0f" % float(out[0]), "%.0f" % float(out[1])
    except Exception:
        return "--", "--"


def ping():
    """TCP connect time to 1.1.1.1:443 in ms."""
    try:
        t = time.perf_counter()
        socket.create_connection(("1.1.1.1", 443), timeout=1).close()
        return f"{(time.perf_counter() - t) * 1000:.0f}"
    except Exception:
        return "--"


def uptime():
    s = int(time.time() - psutil.boot_time())
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    return f"{d}d {h}h" if d else f"{h}h {m}m"
