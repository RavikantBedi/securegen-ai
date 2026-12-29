FROM alpine:3.24@sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf
RUN apk upgrade --no-cache && apk add --no-cache 'nginx>=1.30.9-r0'
COPY infra/nginx.conf /etc/nginx/nginx.conf
COPY infra/edge.conf /etc/nginx/conf.d/default.conf
COPY frontend/ /usr/share/nginx/html/
USER nginx
CMD ["nginx","-g","daemon off;"]
