#!/bin/bash
set -e
BANGLE_ADDR="ble://CE:B4:F7:C7:3A:F6"

usage() {
  echo "Usage: $0 [download|delete|list]"
  echo "  list     - List jog files on Bangle"
  echo "  download - Download jog files to current directory"
  echo "  delete   - Delete jog files from Bangle storage"
  exit 1
}

[ $# -eq 1 ] || usage

ACTION=$1

echo "Listing jog files on Bangle..."
FILES=$(espruino --port "$BANGLE_ADDR" -e "require('Storage').list().filter(f=>f.startsWith('jog')).forEach(f=>print(f))" 2>/dev/null | grep '^jog')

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
      espruino --port "$BANGLE_ADDR" --storage-read "$FILE" > "$FILE"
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
  *)
    usage
    ;;
esac
