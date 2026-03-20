FROM node:20-alpine AS builder

WORKDIR /app

COPY frontend-demo/package*.json /app/
RUN npm ci

COPY frontend-demo /app
RUN npm run build

FROM nginx:1.27-alpine

COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80
