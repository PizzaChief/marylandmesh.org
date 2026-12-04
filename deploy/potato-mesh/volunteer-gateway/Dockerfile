FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY gateway.py /app/gateway.py
RUN addgroup -S gateway && adduser -S -G gateway gateway \
    && mkdir -p /data && chown gateway:gateway /data
USER gateway
EXPOSE 41448
ENTRYPOINT ["python", "/app/gateway.py"]
