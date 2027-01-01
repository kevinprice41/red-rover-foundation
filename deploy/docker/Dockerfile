# syntax=docker/dockerfile:1
FROM node:22-bookworm-slim AS web
WORKDIR /src/web
ENV NPM_CONFIG_UPDATE_NOTIFIER=false
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY --from=web /src/web/dist ./web
RUN pip install --no-cache-dir .
ENV LISTEN_HOST=0.0.0.0 LISTEN_PORT=8080 WEB_ROOT=/app/web
EXPOSE 8080
USER 65532
CMD ["red-rover-foundation"]
