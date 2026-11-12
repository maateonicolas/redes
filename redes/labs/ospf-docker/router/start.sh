#!/bin/sh
set -eu
ip route flush default
exec /usr/lib/frr/docker-start
