BANGLE_ADDR="CE:B4:F7:C7:3A:F6"
espruino --port CE:B4:F7:C7:3A:F6 -e "require('Storage').list().filter(f=>f.startsWith('jog')).forEach(f=>print(f))"