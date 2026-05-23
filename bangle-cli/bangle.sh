#!/bin/bash
set -e
BANGLE_ADDR="CE:B4:F7:C7:3A:F6"

usage() {
  echo "Usage: $0 <command>"
  echo ""
  echo "Commands:"
  echo "  upload    - Upload app files to Bangle"
  echo "  list      - List jog files on Bangle"
  echo "  list-all  - List all files on Bangle storage"
  echo "  download  - Download jog files to current directory"
  echo "  delete    - Delete jog files from Bangle storage"
  exit 1
}

[ $# -eq 1 ] || usage

ACTION=$1

# Run espruino with retries; strips the '--] ' prefix espruino adds to print() output.
# Usage: espruino_run <max_attempts> <espruino args...>
espruino_run() {
  local max=$1; shift
  local output=""
  for attempt in $(seq 1 "$max"); do
    output=$(espruino "$@" 2>/dev/null | sed 's/^--\] //' | grep -v '^Espruino\|^---\|^Connecting\|^Upload\|^Connected\|^BT>\|^ *$')
    if [ -n "$output" ]; then
      echo "$output"
      return 0
    fi
    [ "$attempt" -lt "$max" ] && sleep 2
  done
  return 1
}

case "$ACTION" in
  upload)
    echo "Uploading app files..."
    espruino --port "$BANGLE_ADDR" jogpacer.app.js
    # espruino --port "$BANGLE_ADDR" jogpacer.icon.js
    espruino --port "$BANGLE_ADDR" jogpacer.info
    echo "Upload complete."
    ;;
  list-all)
    echo "Listing all files on Bangle storage..."
    espruino_run 3 --port "$BANGLE_ADDR" -e "print(require('Storage').list().join('\n'))" || echo "Could not connect to Bangle."
    ;;
  list|download|delete)
    echo "Listing jog files on Bangle..."
    FILES=$(espruino_run 3 --port "$BANGLE_ADDR" -e "print(require('Storage').list().filter(f=>f.startsWith('jog-')).join('\n'))" | grep '^jog-' || true)

    if [ -z "$FILES" ]; then
      echo "No jog files found."
      exit 0
    fi

    case "$ACTION" in
      list)
        echo "$FILES"
        ;;
      download)
        for FILE in $FILES; do
          echo "Downloading $FILE..."
          espruino_run 3 --port "$BANGLE_ADDR" -e "print(require('Storage').read('$FILE'))" > "$FILE"
          echo "Saved: $FILE"
        done
        echo "All jog files downloaded."
        ;;
      delete)
        for FILE in $FILES; do
          echo "Deleting $FILE from Bangle..."
          espruino --port "$BANGLE_ADDR" -e "require('Storage').erase('$FILE')"
          echo "Deleted: $FILE"
        done
        echo "All jog files deleted from Bangle."
        ;;
    esac
    ;;
  *)
    usage
    ;;
esac
