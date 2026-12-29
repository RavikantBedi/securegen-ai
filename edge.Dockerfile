FROM alpine:3.25@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
RUN apk upgrade --no-cache && apk add --no-cache 'nginx>=1.30.9-r0'
COPY infra/nginx.conf /etc/nginx/nginx.conf
COPY infra/edge.conf /etc/nginx/conf.d/default.conf
COPY frontend/ /usr/share/nginx/html/
USER nginx
CMD ["nginx","-g","daemon off;"]
