"""FastAPI service: Power Automate POSTs a file reference; we OCR it via Graph."""
import logging
import os
import posixpath

from fastapi import FastAPI, HTTPException, Request

import graph
import ocr_core
from config import Config

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("app")

app = FastAPI(title="SharePoint OCR Service")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ocrpdf")
async def ocr_pdf(request: Request):
    # --- parse body (site/library default to .env if omitted) ---
    try:
        body = await request.json()
        file_path = body["file_path"]
        site_hostname = body.get("site_hostname", Config.SITE_HOSTNAME)
        site_path = body.get("site_path", Config.SITE_PATH)
        library = body.get("library", Config.LIBRARY_NAME)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid body (need file_path): {e}")

    try:
        drive_id = graph.resolve_drive(site_hostname, site_path, library)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not resolve library '{library}': {e}")

    # --- loop guard ---
    try:
        if graph.get_field(drive_id, file_path, Config.OCR_STATUS_COLUMN) == Config.OCR_STATUS_VALUE:
            return {"status": "skipped", "reason": "already processed", "file": file_path}
    except Exception as e:  # noqa: BLE001
        log.warning("Status read failed (%s); continuing.", e)

    try:
        data = graph.download(drive_id, file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download failed: {e}")

    file_name = posixpath.basename(file_path)
    try:
        result = ocr_core.process_document(data, file_name)
    except Exception as e:
        log.exception("OCR failed")
        raise HTTPException(status_code=500, detail=f"OCR failed: {e}")

    col, val = Config.OCR_STATUS_COLUMN, Config.OCR_STATUS_VALUE
    try:
        if result["action"] == "skip":
            graph.set_field(drive_id, file_path, col, val)
            return {"status": "skipped", "reason": result.get("reason"), "file": file_path}

        if result["action"] == "replace":
            graph.upload(drive_id, file_path, result["pdf"])
            graph.set_field(drive_id, file_path, col, val)
            return {"status": "success", "route": result["route"], "file": file_path,
                    "characters": len(result.get("text", ""))}

        # sibling: image / Word -> new .pdf next to the original
        folder = posixpath.dirname(file_path)
        target = posixpath.join(folder, result["out_name"]) if folder else result["out_name"]
        graph.upload(drive_id, target, result["pdf"])

        print("OCR_STATUS_COLUMN =", col)
        print("OCR_STATUS_VALUE  =", val)
        graph.set_field(drive_id, file_path, col, val)
        return {"status": "success", "route": result["route"], "file": file_path,
                "output": target, "characters": len(result.get("text", ""))}
    except Exception as e:
        log.exception("Write-back failed")
        raise HTTPException(status_code=500, detail=f"Write-back failed: {e}")
