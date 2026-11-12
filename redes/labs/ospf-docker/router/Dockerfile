FROM quay.io/frrouting/frr:10.7.1@sha256:e995beaa50fdc9edb35eadcfefa29b7f062cc06f2b812613789b68fa541554d2
USER root
RUN apk add --no-cache iproute2 tcpdump \
    && sed -i 's/^ospfd=no/ospfd=yes/' /etc/frr/daemons
COPY frr.conf vtysh.conf /etc/frr/
RUN chown frr:frr /etc/frr/frr.conf /etc/frr/vtysh.conf \
    && chmod 640 /etc/frr/frr.conf /etc/frr/vtysh.conf
COPY start.sh /usr/local/bin/router-start.sh
CMD ["sh", "/usr/local/bin/router-start.sh"]
