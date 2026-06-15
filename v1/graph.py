"""Microsoft Graph helpers: token, site/drive resolution, download, upload, status."""
import logging
import time
from urllib.parse import quote

import requests

from config import Config

log = logging.getLogger("graph")
GRAPH = "https://graph.microsoft.com/v1.0"
LOGIN = "https://login.microsoftonline.com"

_token = {"value": None, "exp": 0.0}
_site_cache: dict = {}
_drive_cache: dict = {}


def get_token() -> str:
    if _token["value"] and time.time() < _token["exp"] - 60:
        return _token["value"]
    url = f"{LOGIN}/{Config.TENANT_ID}/oauth2/v2.0/token"
    data = {
        "client_id": Config.CLIENT_ID,
        "client_secret": Config.CLIENT_SECRET,
        "scope": "https://graph.microsoft.com/.default",
        "grant_type": "client_credentials",
    }
    r = requests.post(url, data=data, timeout=30)
    r.raise_for_status()
    j = r.json()
    _token["value"] = j["access_token"]
    _token["exp"] = time.time() + int(j.get("expires_in", 3600))
    return _token["value"]


def _headers(content_type: str | None = None) -> dict:
    h = {"Authorization": f"Bearer {get_token()}"}
    if content_type:
        h["Content-Type"] = content_type
    return h


def _enc(path: str) -> str:
    return quote(path.lstrip("/"), safe="/")


def get_site_id(hostname: str, site_path: str) -> str:
    key = (hostname, site_path)
    if key not in _site_cache:
        r = requests.get(f"{GRAPH}/sites/{hostname}:{site_path}", headers=_headers(), timeout=30)
        r.raise_for_status()
        _site_cache[key] = r.json()["id"]
    return _site_cache[key]


def get_drive_id(site_id: str, library_name: str) -> str:
    """Resolve a NAMED library (e.g. OCRProject), not the default /drive.

    Matches the library by display name (case-insensitive) OR by the URL slug
    at the end of its webUrl, so 'OCRProject' still matches a library whose
    display name is 'OCR Project'.
    """
    key = (site_id, library_name)
    if key not in _drive_cache:
        r = requests.get(f"{GRAPH}/sites/{site_id}/drives", headers=_headers(), timeout=30)
        r.raise_for_status()
        drives = r.json().get("value", [])
        target = library_name.strip().lower()
        match = None
        for d in drives:
            name = (d.get("name") or "").strip().lower()
            weburl = (d.get("webUrl") or "").rstrip("/").lower()
            if name == target or weburl.endswith("/" + target):
                match = d
                break
        if not match:
            available = ", ".join(repr(d.get("name", "?")) for d in drives) or "(none)"
            raise RuntimeError(
                f"Library '{library_name}' not found. "
                f"Available libraries in this site: {available}. "
                f"Set LIBRARY_NAME in .env to one of those."
            )
        _drive_cache[key] = match["id"]
    return _drive_cache[key]


def resolve_drive(hostname: str, site_path: str, library: str) -> str:
    return get_drive_id(get_site_id(hostname, site_path), library)


def download(drive_id: str, file_path: str) -> bytes:
    url = f"{GRAPH}/drives/{drive_id}/root:/{_enc(file_path)}:/content"
    r = requests.get(url, headers=_headers(), timeout=120)
    r.raise_for_status()
    return r.content


def upload(drive_id: str, file_path: str, data: bytes) -> dict:
    """PUT content to a path. Same path -> replace in place (keeps version history)."""
    url = f"{GRAPH}/drives/{drive_id}/root:/{_enc(file_path)}:/content"
    r = requests.put(url, headers=_headers("application/pdf"), data=data, timeout=300)
    r.raise_for_status()
    return r.json()


def get_field(drive_id: str, file_path: str, column: str):
    url = f"{GRAPH}/drives/{drive_id}/root:/{_enc(file_path)}:/listItem/fields"
    r = requests.get(url, headers=_headers(), timeout=30)
    r.raise_for_status()
    return r.json().get(column)


# def set_field(drive_id: str, file_path: str, column: str, value: str) -> dict:
#     url = f"{GRAPH}/drives/{drive_id}/root:/{_enc(file_path)}:/listItem/fields"
#     r = requests.patch(url, headers=_headers("application/json"), json={column: value}, timeout=30)
#     r.raise_for_status()
#     return r.json()
def set_field(drive_id: str, file_path: str, column: str, value: str) -> dict:
    url = f"{GRAPH}/drives/{drive_id}/root:/{_enc(file_path)}:/listItem/fields"

    payload = {column: value}

    print("\n========== GRAPH PATCH ==========")
    print("URL:", url)
    print("FILE:", file_path)
    print("COLUMN:", column)
    print("VALUE:", value)
    print("PAYLOAD:", payload)

    r = requests.patch(
        url,
        headers=_headers("application/json"),
        json=payload,
        timeout=30,
    )

    print("STATUS:", r.status_code)
    print("RESPONSE BODY:")
    print(r.text)
    print("=================================\n")

    r.raise_for_status()
    return r.json()