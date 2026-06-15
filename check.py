"""Preflight check: are env, system tools, and Graph wiring all in place?
Run:  python check.py
"""
import os
import shutil
import subprocess
import sys

from config import Config


def mark(b: bool) -> str:
    return "OK     " if b else "MISSING"


def check_env() -> bool:
    print("== Environment (.env) ==")
    fields = ["TENANT_ID", "CLIENT_ID", "CLIENT_SECRET",
              "SITE_HOSTNAME", "SITE_PATH", "LIBRARY_NAME"]
    all_set = True
    for f in fields:
        v = getattr(Config, f)
        present = bool(v)
        all_set &= present
        shown = "(set)" if (f == "CLIENT_SECRET" and present) else (v or "-")
        print(f"  [{mark(present)}] {f} = {shown}")
    return all_set


def check_tools() -> bool:
    print("== System tools ==")
    gs = "gswin64c" if os.name == "nt" else "gs"   # Ghostscript binary differs on Windows
    tools = {
        "tesseract": ["tesseract", "--version"],
        "ghostscript": [gs, "--version"],
        "libreoffice": ["soffice", "--version"],
    }
    all_ok = True
    for name, cmd in tools.items():
        path = shutil.which(cmd[0])
        present = bool(path)
        all_ok &= present
        ver = ""
        if present:
            try:
                ver = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.splitlines()[0]
            except Exception:  # noqa: BLE001
                ver = "(version unknown)"
        print(f"  [{mark(present)}] {name}: {ver or path or '-'}")
    return all_ok


def check_graph() -> bool:
    print("== Graph connectivity ==")
    try:
        import graph
        graph.get_token()
        print("  [OK     ] token acquired")
        sid = graph.get_site_id(Config.SITE_HOSTNAME, Config.SITE_PATH)
        print(f"  [OK     ] site resolved: {sid[:48]}")
        graph.get_drive_id(sid, Config.LIBRARY_NAME)
        print(f"  [OK     ] library '{Config.LIBRARY_NAME}' resolved")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  [MISSING] Graph check failed: {e}")
        return False


if __name__ == "__main__":
    env_ok = check_env(); print()
    tools_ok = check_tools(); print()
    if env_ok:
        graph_ok = check_graph()
    else:
        print("== Graph connectivity ==\n  [SKIP   ] fill in .env first")
        graph_ok = False
    print()
    print("All good — ready to run." if (env_ok and tools_ok and graph_ok)
          else "Some checks need attention (see above).")
    sys.exit(0 if (env_ok and tools_ok) else 1)
