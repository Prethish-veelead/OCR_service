"""Probe what the app can actually DO on the SharePoint site: read vs write.

Run:  py check_access.py
Reuses .env + graph.py. The read/write probes are empirical (they actually
try an operation), which is more reliable than reading the permission grants
(listing grants needs Sites.FullControl.All, which the app usually lacks).
"""
import sys

import requests

import graph
from config import Config
from graph import GRAPH, _headers


def main() -> None:
    print("== Auth + resolution ==")
    try:
        graph.get_token()
        print("  [OK] token acquired")
        site_id = graph.get_site_id(Config.SITE_HOSTNAME, Config.SITE_PATH)
        print(f"  [OK] site: {site_id[:55]}")
        drive_id = graph.get_drive_id(site_id, Config.LIBRARY_NAME)
        print(f"  [OK] library '{Config.LIBRARY_NAME}' resolved")
    except Exception as e:  # noqa: BLE001
        print("  [FAIL]", e)
        sys.exit(1)

    # ---- READ probe ----
    print("\n== READ probe (list library root) ==")
    try:
        r = requests.get(f"{GRAPH}/drives/{drive_id}/root/children?$top=3",
                         headers=_headers(), timeout=30)
        if r.ok:
            names = [c.get("name") for c in r.json().get("value", [])]
            print(f"  [OK] READ allowed. Sample items at root: {names}")
        else:
            print(f"  [FAIL] READ {r.status_code}: {r.text[:140]}")
    except Exception as e:  # noqa: BLE001
        print("  [ERR] READ:", e)

    # ---- WRITE probe (upload a tiny temp file, then delete it) ----
    print("\n== WRITE probe (upload + delete a temp file) ==")
    test_name = "_ocr_access_test.txt"
    put_url = f"{GRAPH}/drives/{drive_id}/root:/{test_name}:/content"
    try:
        r = requests.put(put_url, headers=_headers("text/plain"),
                         data=b"ocr access test", timeout=30)
        if r.ok:
            print("  [OK] WRITE allowed (upload succeeded)")
            item_id = r.json().get("id")
            d = requests.delete(f"{GRAPH}/drives/{drive_id}/items/{item_id}",
                                headers=_headers(), timeout=30)
            print("  [OK] cleanup: test file deleted" if d.ok
                  else f"  [WARN] could not delete test file ({d.status_code}) — remove '{test_name}' manually")
        elif r.status_code == 403:
            print("  [FAIL] WRITE FORBIDDEN (403) -> app is READ-ONLY.")
            print("         Fix: grant the 'write' role (Sites.Selected) or use Sites.ReadWrite.All.")
        else:
            print(f"  [FAIL] WRITE {r.status_code}: {r.text[:160]}")
    except Exception as e:  # noqa: BLE001
        print("  [ERR] WRITE:", e)

    # ---- Permission grants (informational; often blocked) ----
    print("\n== Permission grants on the site (informational) ==")
    try:
        r = requests.get(f"{GRAPH}/sites/{site_id}/permissions",
                         headers=_headers(), timeout=30)
        if r.ok:
            for p in r.json().get("value", []):
                ids = p.get("grantedToIdentitiesV2") or p.get("grantedToIdentities") or []
                apps = [i.get("application", {}).get("displayName") for i in ids]
                print(f"  roles={p.get('roles')}  apps={apps}")
        else:
            print(f"  (cannot list grants: {r.status_code} — needs Sites.FullControl.All; "
                  f"normal. Trust the READ/WRITE probes above.)")
    except Exception as e:  # noqa: BLE001
        print("  (skipped:", e, ")")


if __name__ == "__main__":
    main()
