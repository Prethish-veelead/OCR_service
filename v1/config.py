# # import os
# # from dotenv import load_dotenv

# # load_dotenv()


# # class Config:
# #     # Microsoft Graph (Entra app)
# #     TENANT_ID = os.getenv("TENANT_ID", "")
# #     CLIENT_ID = os.getenv("CLIENT_ID", "")
# #     CLIENT_SECRET = os.getenv("CLIENT_SECRET", "")

# #     # SharePoint target
# #     SITE_HOSTNAME = os.getenv("SITE_HOSTNAME", "")
# #     SITE_PATH = os.getenv("SITE_PATH", "")
# #     LIBRARY_NAME = os.getenv("LIBRARY_NAME", "")

# #     # OCR
# #     OCR_LANGUAGES = os.getenv("OCR_LANGUAGES", "eng")
# #     IMAGE_DPI = int(os.getenv("IMAGE_DPI", "300"))
# #     TEXT_LAYER_MIN = int(os.getenv("TEXT_LAYER_MIN", "16"))

# #     # Loop guard
# #     OCR_STATUS_COLUMN = os.getenv("OCR_STATUS_COLUMN", "OCRStatus")
# #     OCR_STATUS_VALUE = os.getenv("OCR_STATUS_VALUE", "Processed")
# import os
# from dotenv import load_dotenv

# load_dotenv()


# class Config:
#     # Microsoft Graph (Entra app)
#     TENANT_ID = os.getenv("TENANT_ID", "")
#     CLIENT_ID = os.getenv("CLIENT_ID", "")
#     CLIENT_SECRET = os.getenv("CLIENT_SECRET", "")

#     # SharePoint target
#     SITE_HOSTNAME = os.getenv("SITE_HOSTNAME", "")
#     SITE_PATH = os.getenv("SITE_PATH", "")
#     LIBRARY_NAME = os.getenv("LIBRARY_NAME", "")

#     # OCR
#     OCR_LANGUAGES = os.getenv("OCR_LANGUAGES", "eng")
#     IMAGE_DPI = int(os.getenv("IMAGE_DPI", "300"))
#     TEXT_LAYER_MIN = int(os.getenv("TEXT_LAYER_MIN", "16"))

#     # Status column + the values written to it
#     OCR_STATUS_COLUMN = os.getenv("OCR_STATUS_COLUMN", "OCRStatus")
#     STATUS_DONE      = os.getenv("STATUS_DONE", "Processed")            # PDF OCR'd in place
#     STATUS_CONVERTED = os.getenv("STATUS_CONVERTED", "Converted to PDF") # image/Word -> new PDF
#     STATUS_SKIPPED   = os.getenv("STATUS_SKIPPED", "No OCR Needed")      # already searchable
#     STATUS_FAILED    = os.getenv("STATUS_FAILED", "Failed")             # error during processing

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Microsoft Graph (Entra app)
    TENANT_ID = os.getenv("TENANT_ID", "")
    CLIENT_ID = os.getenv("CLIENT_ID", "")
    CLIENT_SECRET = os.getenv("CLIENT_SECRET", "")

    # SharePoint target
    SITE_HOSTNAME = os.getenv("SITE_HOSTNAME", "")
    SITE_PATH = os.getenv("SITE_PATH", "")
    LIBRARY_NAME = os.getenv("LIBRARY_NAME", "")

    # OCR
    OCR_LANGUAGES = os.getenv("OCR_LANGUAGES", "eng")
    IMAGE_DPI = int(os.getenv("IMAGE_DPI", "300"))
    TEXT_LAYER_MIN = int(os.getenv("TEXT_LAYER_MIN", "16"))

    # Status column + the values written to it
    OCR_STATUS_COLUMN = os.getenv("OCR_STATUS_COLUMN", "OCRStatus")
    STATUS_DONE      = os.getenv("STATUS_DONE", "Processed")            # PDF OCR'd in place
    STATUS_CONVERTED = os.getenv("STATUS_CONVERTED", "Converted to PDF") # image/Word -> new PDF
    STATUS_SKIPPED   = os.getenv("STATUS_SKIPPED", "No OCR Needed")      # already searchable
    STATUS_FAILED    = os.getenv("STATUS_FAILED", "Failed")             # error during processing
    STATUS_NO_TEXT   = os.getenv("STATUS_NO_TEXT", "No Text Found")     # OCR ran but found nothing

    # below this many non-whitespace chars, treat the OCR result as "no text"
    NO_TEXT_MIN_CHARS = int(os.getenv("NO_TEXT_MIN_CHARS", "3"))