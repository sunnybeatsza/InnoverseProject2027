from pathlib import Path

from dotenv import dotenv_values
import httpx


class SummarizationUnavailableError(RuntimeError):
    pass


async def summarize_text(text: str) -> str:
    env_path = Path(__file__).resolve().parent.parent / ".env"
    env = dotenv_values(env_path)
    api_key = env.get("OPENROUTER_API_KEY")
    model = env.get("OPENROUTER_MODEL")



    print(
        "[summarizer] configuration:",
        f"OPENROUTER_API_KEY={'set' if api_key else 'missing'},",
        f"OPENROUTER_MODEL={'set' if model else 'missing'}",
    )

    if not api_key:
        print("[summarizer] missing OPENROUTER_API_KEY")
        raise SummarizationUnavailableError(
            "OPENROUTER_API_KEY is not configured."
        )

    if not model:
        print("[summarizer] missing OPENROUTER_MODEL")
        raise SummarizationUnavailableError(
            "OPENROUTER_MODEL is not configured."
        )

    print(f"[summarizer] using model: {model}")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Summarize the supplied text into 3-5 concise main "
                    "points. Preserve important names, decisions, and "
                    "numbers. Use one bullet per line and do not add "
                    "information that is not in the supplied text."
                ),
            },
            {
                "role": "user",
                "content": text,
            },
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
            )
    except httpx.HTTPError as error:
        print(
            "[summarizer] HTTP request error:",
            f"{type(error).__name__}: {error}",
        )
        raise SummarizationUnavailableError(
            "Could not contact the OpenRouter API."
        ) from error

    print(f"[summarizer] OpenRouter status: {response.status_code}")

    if response.status_code >= 400:
        try:
            error_body = response.json()
            provider_message = error_body.get("error", {}).get("message")
        except (ValueError, AttributeError) as error:
            print(
                "[summarizer] could not parse provider error response:",
                f"{type(error).__name__}: {error}",
            )
            provider_message = None

        print(
            "[summarizer] provider error:",
            provider_message or "no provider message returned",
        )
        raise SummarizationUnavailableError(
            provider_message
            or f"OpenRouter request failed with status {response.status_code}."
        )

    try:
        response_body = response.json()
        print(
            "[summarizer] response JSON keys:",
            sorted(response_body.keys()),
        )
        summary = response_body["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        print(
            "[summarizer] unexpected successful response:",
            f"{type(error).__name__}: {error}",
        )
        raise SummarizationUnavailableError(
            "OpenRouter returned an unexpected response."
        ) from error

    if not isinstance(summary, str) or not summary.strip():
        print(
            "[summarizer] summary is",
            "not a string" if not isinstance(summary, str) else "empty",
        )
        raise SummarizationUnavailableError(
            "OpenRouter returned an empty summary."
        )

    print(
        "[summarizer] summary received:",
        f"{len(summary.strip())} characters",
    )
    return summary.strip()
