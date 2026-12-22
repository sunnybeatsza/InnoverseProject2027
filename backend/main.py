from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

app = FastAPI(title="Innoverse Form API")

MAX_BYTES = 10 * 1024 * 1024


@app.post("/api/text")
async def submit_text(
    text: Annotated[str | None, Form()] = None,
    file: Annotated[UploadFile | None, File()] = None,
):
    # The frontend sends exactly one mode, but the backend must enforce that
    # rather than relying on browser code.
    if (text is None) == (file is None):
        raise HTTPException(
            status_code=400,
            detail="Provide text or one text file.",
        )

    if text is not None:
        if not text.strip():
            raise HTTPException(
                status_code=400,
                detail="Enter text or select a .txt file.",
            )

        encoded_text = text.encode("utf-8")
        if len(encoded_text) > MAX_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Text exceeds the 10 MB limit.",
            )

        return {
            "characters": len(text),
            "source": "text",
        }

    # A file object is guaranteed to exist here because of the one-mode check.
    if file is None:
        raise HTTPException(
            status_code=400,
            detail="A text file is required.",
        )

    filename = file.filename or ""
    if Path(filename).suffix.lower() != ".txt":
        raise HTTPException(
            status_code=400,
            detail="Only .txt files are supported.",
        )

    # Reading MAX_BYTES + 1 lets us detect an oversized file without
    # necessarily loading an arbitrarily large file into memory.
    file_bytes = await file.read(MAX_BYTES + 1)
    if len(file_bytes) > MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 10 MB limit.",
        )

    try:
        decoded_text = file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="The file must contain valid UTF-8 text.",
        )

    return {
        "characters": len(decoded_text),
        "source": "file",
    }