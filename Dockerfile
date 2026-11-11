FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir . && playwright install --with-deps chromium
RUN useradd --create-home agent && mkdir /data && chown agent:agent /data
USER agent
ENV AG_BOR_DATA_DIR=/data
EXPOSE 8000
CMD ["uvicorn", "ag_bor.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
