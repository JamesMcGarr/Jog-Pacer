# Bangle.js 2 — Raspberry Pi Setup

Bangle.js MAC address: `CE:B4:F7:C7:3A:F6`

## First-time setup

### 1. Install espruino CLI
```bash
pnpm install -g espruino
```

### 2. Find the Bangle (confirm it's advertising)
Wake the Bangle by pressing its button, then scan:
```bash
sudo hcitool lescan
# Look for: CE:B4:F7:C7:3A:F6 Bangle.js 3af6
# Press Ctrl+C to stop
```

### 3. Pair and trust the Bangle
```bash
bluetoothctl
```
Inside the prompt:
```
power on
scan on
# wait for "Bangle.js 3af6" to appear
pair CE:B4:F7:C7:3A:F6
trust CE:B4:F7:C7:3A:F6
disconnect CE:B4:F7:C7:3A:F6
scan off
quit
```

---

## Daily use

### List jog files on the Bangle
```bash
./download.sh list
```

### Download jog files to this folder
```bash
./download.sh download
```

### Delete jog files from Bangle storage
```bash
./download.sh delete
```

### Upload app files to the Bangle
```bash
./upload.sh
```

---

## Troubleshooting

### Bangle not found
- Wake the Bangle (press button, screen must be on)
- Make sure it is not connected to another device (phone, PC)
- Restart Bluetooth:
  ```bash
  sudo systemctl restart bluetooth
  sudo hciconfig hci0 down && sudo hciconfig hci0 up
  ```
- Confirm it is advertising:
  ```bash
  sudo hcitool lescan
  ```

### "Device not found" after it was paired before
```bash
sudo systemctl restart bluetooth
bluetoothctl
power on
scan on
# wait for Bangle to appear, then:
disconnect CE:B4:F7:C7:3A:F6
quit
```
Then retry.

### Connection stuck / ghost connection from previous attempt
```bash
bluetoothctl disconnect CE:B4:F7:C7:3A:F6
```

### "Unable to open device" / BLE permission error
Node needs the `CAP_NET_RAW` capability to access BLE without `sudo`. Run once after installing or updating Node:
```bash
sudo setcap cap_net_raw+eip $(readlink -f $(which node))
```
Test the connection:
```bash
espruino --port CE:B4:F7:C7:3A:F6 -e "print(process.version)"
```
A successful connection prints the Espruino firmware version and exits.

### Docs

- https://www.npmjs.com/package/espruino

### Hot reload app 

Go to https://www.espruino.com/ide/remote/

Get the Bridge's Peer ID

`espruino --remote f40474e5-5813-4b39-8235-331eca9fa1ce --watch jogpacer.app.js`

### Map

- `python3 route_map.py logs/jog-20260514-195916.csv`
- `python analytics/route_map.py logs/jog-20260522-194821.csv --no-tiles`
