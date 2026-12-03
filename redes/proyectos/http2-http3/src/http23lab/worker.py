"""Ejecuta un intento en el cliente Linux y devuelve el resultado al controlador."""

import asyncio
import json
import sys

from .clients import attempt

if __name__ == "__main__":
    protocol, timeout = sys.argv[1:]
    print(json.dumps(asyncio.run(attempt(protocol, sys.stdin.read(), float(timeout)))))
