#!/bin/sh
set -eu
ip route replace default via "$ROUTER" dev eth0
exec sleep infinity
