FROM ghcr.io/astral-sh/uv@sha256:9a080616fc96583cc7014041433121eec66b0e00d255a25b4d9ba81397716fbb AS uv

FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS builder

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy

WORKDIR /build

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH"

RUN groupadd --gid 10001 coffeeops \
    && useradd --uid 10001 --gid 10001 \
       --no-create-home \
       --shell /usr/sbin/nologin coffeeops \
    && install -d -o 10001 -g 10001 -m 0700 \
       /var/lib/coffeeops

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv

COPY coffeeops /app/coffeeops

USER 10001:10001

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "coffeeops.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8001", "--no-proxy-headers"]
