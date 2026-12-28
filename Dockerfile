FROM python:3.12-slim
WORKDIR /app
COPY receipt_sprite ./receipt_sprite
ENV HOST=0.0.0.0 PORT=8080 LEDGER_PATH=/data/ledger.json
CMD ["python3", "-m", "receipt_sprite.server"]
