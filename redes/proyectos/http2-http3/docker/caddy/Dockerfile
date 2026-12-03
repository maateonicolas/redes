FROM caddy:2.10.2-alpine
RUN apk add --no-cache curl iproute2 iproute2-tc
COPY Caddyfile /etc/caddy/Caddyfile
RUN mkdir -p /srv && dd if=/dev/zero of=/srv/payload.bin bs=1048576 count=1
