#!/bin/bash
BANGLE_ADDR="ble://CE:B4:F7:C7:3A:F6"
espruino --port "$BANGLE_ADDR" jogpacer.app.js
# espruino --port "$BANGLE_ADDR" jogpacer.icon.js
espruino --port "$BANGLE_ADDR" jogpacer.info
