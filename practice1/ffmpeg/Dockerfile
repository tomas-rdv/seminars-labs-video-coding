FROM alpine:3.21

RUN apk add --no-cache ffmpeg python3 openjpeg-tools

WORKDIR /app

COPY server.py .

CMD ["python3", "server.py"]
