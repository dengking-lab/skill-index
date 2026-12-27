FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml LICENSE ./
COPY skill_index ./skill_index

RUN useradd --create-home --uid 10001 appuser
USER 10001:10001

HEALTHCHECK --interval=60s --timeout=5s --retries=3 CMD python3 -c "import skill_index" || exit 1

ENTRYPOINT ["python3", "-m", "skill_index", "mcp"]
