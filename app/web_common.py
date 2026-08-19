from fastapi import Request


async def add_security_headers(request: Request, call_next):
    """Add simple reusable HTTP headers for a local coursework web app.

    This component is adapted from the earlier LocalGPT web scaffold. It is not
    specific to attendance registration, so it is kept as a small common helper.
    """
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


def health_payload() -> dict[str, str]:
    """Return a small health-check payload used by tests and demonstrations."""
    return {"status": "ok", "service": "Student Registration System"}
