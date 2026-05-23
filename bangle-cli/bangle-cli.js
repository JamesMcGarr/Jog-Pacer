#!/usr/bin/env node
'use strict';

const readline = require('readline');
const fs = require('fs');
const path = require('path');
const Module = require('module');
const { execSync } = require('child_process');

const BANGLE_ADDR = 'CE:B4:F7:C7:3A:F6';
const APP_DIR = __dirname;
const UPLOAD_FILES = ['jogpacer.app.js', 'jogpacer.info'];

// ── Load espruino module (sets NODE_PATH from pnpm wrapper) ────────────────
function loadEspruinoModule() {
  const binPath = execSync('which espruino', { encoding: 'utf8' }).trim();
  const wrapper = fs.readFileSync(binPath, 'utf8');
  const match = wrapper.match(/NODE_PATH="([^"]+)"/);
  if (match) {
    process.env.NODE_PATH = match[1];
    Module._initPaths();
  }
  return require('espruino');
}

const espruinoModule = loadEspruinoModule();

// ── Promise wrappers ───────────────────────────────────────────────────────
function espruinoInit() {
  return new Promise(resolve => {
    // Suppress the "Found /path/to/file.js" spam during module loading
    const origLog = console.log;
    console.log = () => {};
    espruinoModule.init(() => {
      console.log = origLog;
      resolve();
    });
  });
}

function serialOpen(port, onDisconnect) {
  return new Promise((resolve, reject) => {
    global.Espruino.Core.Serial.startListening(() => {});
    global.Espruino.Core.Serial.open(port, (status) => {
      if (status === undefined) reject(new Error('Failed to connect'));
      else resolve();
    }, onDisconnect);
  });
}

function runStatement(js) {
  return new Promise((resolve, reject) => {
    if (!global.Espruino.Core.Serial.isConnected()) {
      return reject(new Error('Not connected'));
    }
    global.Espruino.Core.Utils.executeStatement(js, (result) => {
      resolve(result ? result.trim() : '');
    });
  });
}

function downloadStorageFile(fileName) {
  return new Promise((resolve, reject) => {
    global.Espruino.Core.Utils.downloadFile(fileName, (content) => {
      if (content === undefined) reject(new Error(`File not found on device: ${fileName}`));
      else resolve(content);
    });
  });
}

function uploadStorageFile(fileName, contents) {
  return new Promise((resolve) => {
    global.Espruino.Core.Utils.uploadFile(fileName, contents, resolve);
  });
}

// ── State ──────────────────────────────────────────────────────────────────
let connected = false;

// ── Commands ───────────────────────────────────────────────────────────────
async function cmdConnect(rl) {
  if (connected) { console.log('Already connected.'); return; }
  console.log(`Connecting to ${BANGLE_ADDR}...`);
  await serialOpen(BANGLE_ADDR, () => {
    if (connected) {
      connected = false;
      console.log('\nDisconnected.');
      rl.prompt();
    }
  });
  connected = true;
  console.log('Connected.');
}

function cmdDisconnect() {
  if (!connected) { console.log('Not connected.'); return; }
  global.Espruino.Core.Serial.close();
  // connected flag will be cleared by the onDisconnect callback
}

async function cmdListAll() {
  const result = await runStatement("print(require('Storage').list().join('\\n'))");
  if (result) console.log(result);
  else console.log('(no files)');
}

async function getJogFiles() {
  const result = await runStatement(
    "print(require('Storage').list().filter(f=>f.startsWith('jog-')).join('\\n'))"
  );
  if (!result) return [];
  return result.split('\n').map(f => f.trim()).filter(f => /^jog-/.test(f));
}

async function cmdList() {
  const files = await getJogFiles();
  if (files.length === 0) console.log('No jog files found.');
  else files.forEach(f => console.log(f));
}

async function cmdDownload() {
  const files = await getJogFiles();
  if (files.length === 0) { console.log('No jog files found.'); return; }
  for (const file of files) {
    console.log(`Downloading ${file}...`);
    const content = await downloadStorageFile(file);
    fs.writeFileSync(path.join(APP_DIR, file), content);
    console.log(`Saved: ${file}`);
  }
  console.log('All jog files downloaded.');
}

async function cmdDelete() {
  const files = await getJogFiles();
  if (files.length === 0) { console.log('No jog files found.'); return; }
  for (const file of files) {
    console.log(`Deleting ${file}...`);
    await runStatement(`require('Storage').erase(${JSON.stringify(file)})`);
    console.log(`Deleted: ${file}`);
  }
  console.log('All jog files deleted.');
}

async function cmdUpload() {
  for (const file of UPLOAD_FILES) {
    const filePath = path.join(APP_DIR, file);
    if (!fs.existsSync(filePath)) { console.log(`Not found: ${file}`); continue; }
    console.log(`Uploading ${file}...`);
    const contents = fs.readFileSync(filePath, 'utf8');
    await uploadStorageFile(file, contents);
    console.log(`Uploaded: ${file}`);
  }
  console.log('Upload complete.');
}

function printHelp() {
  console.log(`
Commands:
  connect     Connect to Bangle.js
  disconnect  Disconnect from Bangle.js
  list        List jog log files on Bangle
  list-all    List all files in Bangle storage
  upload      Upload app files to Bangle
  download    Download jog files to this directory
  delete      Delete jog files from Bangle storage
  help        Show this help
  exit        Quit
`);
}

// ── Main REPL ──────────────────────────────────────────────────────────────
async function main() {
  process.stdout.write('Initialising...');
  await espruinoInit();
  process.stdout.write(' done.\n');

  // Silence espruino's internal status messages (Connecting, Receiving, etc.)
  global.Espruino.Core.Status = {
    setStatus: () => {},
    hasProgress: () => false,
    incrementProgress: () => {},
  };

  const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout,
    prompt: 'bangle> ',
  });

  console.log("Type 'help' for commands.");
  rl.prompt();

  rl.on('line', async (line) => {
    const cmd = line.trim();
    if (!cmd) { rl.prompt(); return; }

    try {
      const requiresConnection = ['list-all', 'list', 'upload', 'download', 'delete'];
      if (requiresConnection.includes(cmd) && !connected) {
        console.log("Not connected. Run 'connect' first.");
      } else {
        switch (cmd) {
          case 'connect':    await cmdConnect(rl); break;
          case 'disconnect': cmdDisconnect(); break;
          case 'list-all':   await cmdListAll(); break;
          case 'list':       await cmdList(); break;
          case 'download':   await cmdDownload(); break;
          case 'delete':     await cmdDelete(); break;
          case 'upload':     await cmdUpload(); break;
          case 'help':       printHelp(); break;
          case 'exit':
          case 'quit':
            if (connected) global.Espruino.Core.Serial.close();
            process.exit(0);
            break;
          default:
            console.log(`Unknown command: '${cmd}'. Type 'help' for commands.`);
        }
      }
    } catch (err) {
      console.error('Error:', err.message);
    }
    rl.prompt();
  });

  rl.on('close', () => {
    if (connected) global.Espruino.Core.Serial.close();
    process.exit(0);
  });
}

main().catch(err => {
  console.error('Fatal error:', err.message);
  process.exit(1);
});
