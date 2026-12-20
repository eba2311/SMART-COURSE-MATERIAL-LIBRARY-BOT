FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY bot/pyproject.toml /app/bot/pyproject.toml
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -e /app/bot[dev]

COPY bot /app/bot

CMD ["python", "-m", "bot.main"]
