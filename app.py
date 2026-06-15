"""FastAPI service: Power Automate POSTs a file reference; we OCR it via Graph."""
import logging
import posixpath

from fastapi import FastAPI, HTTPException, Request

import graph
import ocr_core
from config import Config

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("app")

app = FastAPI(title="SharePoint OCR Service")
COL = Config.OCR_STATUS_COLUMN
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ocrpdf")
async def ocr_pdf(request: Request):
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

    # loop guard: any non-empty status means already handled
    try:
        current = graph.get_field(drive_id, file_path, COL)
        if current:
            return {"status": "skipped", "reason": f"already handled ({current})",
                    "sharepoint_status": current, "file": file_path}
    except Exception as e:  # noqa: BLE001
        log.warning("Status read failed (%s); continuing.", e)

    try:
        data = graph.download(drive_id, file_path)
        file_name = posixpath.basename(file_path)
        result = ocr_core.process_document(data, file_name)

        if result["action"] == "skip":
            graph.set_field(drive_id, file_path, COL, Config.STATUS_SKIPPED)
            return {"status": "skipped", "reason": result.get("reason"),
                    "sharepoint_status": Config.STATUS_SKIPPED, "file": file_path}

        if result["action"] == "no_text":
            graph.set_field(drive_id, file_path, COL, Config.STATUS_NO_TEXT)
            return {"status": "no_text", "reason": "no extractable text",
                    "sharepoint_status": Config.STATUS_NO_TEXT, "file": file_path,
                    "characters": len((result.get("text") or "").strip())}

        # Word -> replace the .docx in place (stays Word format)
        if result["action"] == "replace_docx":
            graph.upload(drive_id, file_path, result["docx"], content_type=DOCX_MIME)
            graph.set_field(drive_id, file_path, COL, Config.STATUS_DONE)
            return {"status": "success", "route": result["route"],
                    "sharepoint_status": Config.STATUS_DONE, "file": file_path,
                    "characters": len(result.get("text", "").strip())}

        # PDF -> replace in place
        if result["action"] == "replace":
            graph.upload(drive_id, file_path, result["pdf"])
            graph.set_field(drive_id, file_path, COL, Config.STATUS_DONE)
            return {"status": "success", "route": result["route"],
                    "sharepoint_status": Config.STATUS_DONE, "file": file_path,
                    "characters": len(result.get("text", "").strip())}

        # image -> new sibling PDF
        folder = posixpath.dirname(file_path)
        target = posixpath.join(folder, result["out_name"]) if folder else result["out_name"]
        graph.upload(drive_id, target, result["pdf"])
        graph.set_field(drive_id, file_path, COL, Config.STATUS_CONVERTED)
        return {"status": "success", "route": result["route"],
                "sharepoint_status": Config.STATUS_CONVERTED, "file": file_path,
                "output": target, "characters": len(result.get("text", "").strip())}

    except Exception as e:
        log.exception("Processing failed for %s", file_path)
        try:
            graph.set_field(drive_id, file_path, COL, Config.STATUS_FAILED)
        except Exception:  # noqa: BLE001
            log.warning("Could not write '%s' status.", Config.STATUS_FAILED)
        raise HTTPException(status_code=500,
                            detail=f"Processing failed (marked {Config.STATUS_FAILED}): {e}")
