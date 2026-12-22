import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from database import (
    get_submission_content,
    initialize_database,
    insert_submission,
    save_summary,
    save_summary_failure,
    set_summary_pending,
)
from summarizer import SummarizationUnavailableError, summarize_text

MAX_BYTES = 10 * 1024 * 1024


async def summarize_saved_submission(submission_id: int) -> str:
    await run_in_threadpool(set_summary_pending, submission_id)

    submission = await run_in_threadpool(
        get_submission_content,
        submission_id,
    )
    

    if submission is None:
        raise HTTPException(
            status_code=404,
            detail="Saved submission could not be found.",
        )

    try:
        summary = await summarize_text(submission["content"])
        await run_in_threadpool(save_summary, submission_id, summary)
        return summary
    except Exception as error:
        message = str(error) or error.__class__.__name__

        await run_in_threadpool(
            save_summary_failure,
            submission_id,
            message,
        )

        raise


@asynccontextmanager
async def lifespan(application: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Innoverse Form API",
    lifespan=lifespan,
)


def byte_size(text: str) -> int:
    return len(text.encode("utf-8"))


async def write_submission(
    *,
    source: Literal["text", "file"],
    original_filename: str | None,
    content: str,
) -> dict:
    try:
        return await run_in_threadpool(
            insert_submission,
            source=source,
            original_filename=original_filename,
            content=content,
            characters=len(content),
            byte_size=byte_size(content),
        )
    except sqlite3.Error as error:
        raise HTTPException(
            status_code=500,
            detail="The submission could not be saved.",
        ) from error


@app.post("/api/text")
async def submit_text(
    text: Annotated[str | None, Form()] = None,
    file: Annotated[UploadFile | None, File()] = None,
):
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

        text_bytes = text.encode("utf-8")

        if len(text_bytes) > MAX_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Text exceeds the 10 MB limit.",
            )

        saved = await write_submission(
            source="text",
            original_filename=None,
            content=text,
        )

        try:
            summary = await summarize_saved_submission(saved["id"])
        except SummarizationUnavailableError as error:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Submission was saved but summarization is unavailable."
                ),
            ) from error
        except Exception as error:
            raise HTTPException(
                status_code=502,
                detail="Submission was saved but summarization failed.",
            ) from error

        return {
            "characters": len(text),
            "source": "text",
            "write": {
                "status": "inserted",
                "database": "sqlite",
                "table": "submissions",
                "id": saved["id"],
                "created_at": saved["created_at"],
            },
            "summary": {
                "status": "completed",
                "text": summary,
            },
        }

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

    file_bytes = await file.read(MAX_BYTES + 1)

    if len(file_bytes) > MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 10 MB limit.",
        )

    try:
        decoded_text = file_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise HTTPException(
            status_code=400,
            detail="The file must contain valid UTF-8 text.",
        ) from error

    saved = await write_submission(
        source="file",
        original_filename=filename,
        content=decoded_text,
    )

    try:
        summary = await summarize_saved_submission(saved["id"])
    except SummarizationUnavailableError as error:
        raise HTTPException(
            status_code=503,
            detail="Submission was saved but summarization is unavailable.",
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Submission was saved but summarization failed.",
        ) from error

    return {
        "characters": len(decoded_text),
        "source": "file",
        "write": {
            "status": "inserted",
            "database": "sqlite",
            "table": "submissions",
            "id": saved["id"],
            "created_at": saved["created_at"],
        },
        "summary": {
            "status": "completed",
            "text": summary,
        },
    }