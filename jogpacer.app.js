const Storage = require("Storage");

const HR_BUFFER_SIZE = 30;    // samples for median HR
const SPEED_BUFFER_SIZE = 20; // samples for median speed

// Heart rate zones: [low, high] bpm. Karvonen Scale for a 38yo male, RHR 83.
const HR_ZONES = [
  [0,   0],   // Zone 0: rest (no tracking)
  [132, 142], // Zone 1: very light
  [142, 152], // Zone 2: light
  [152, 162], // Zone 3: moderate
  [162, 172], // Zone 4: hard
  [172, 182]  // Zone 5: maximum
];

// Workout Phases: duration (seconds), shouldTrackHR (bool), name, zone, gracePeriod (seconds)
const phases = [
  { dur: 300,  track: true,  name: "Warmup Jog", zone: 1, grace: 150 },
  { dur: 300,  track: false, name: "Rest 1",     zone: 0, grace: 0  },
  { dur: 1200, track: true,  name: "Main Jog",   zone: 2, grace: 90 },
  { dur: 300,  track: false, name: "Rest 2",     zone: 0, grace: 0  },
  { dur: 750,  track: true,  name: "Final Jog",  zone: 3, grace: 60 }
];

let phaseIdx = 0;
let timeLeft = phases[0].dur;
let hr = 0;
let speed = 0;
let steps = 0;
let lat = 0; // New: GPS Latitude
let lon = 0; // New: GPS Longitude
let alertMsg = ""; // New: Screen alert text
let gpsFix = false;
let gpsSats = 0;
let hrBuffer = [];
let speedBuffer = [];
let graceLeft = phases[0].grace;

function hrMedian() {
  if (hrBuffer.length === 0) return 0;
  let sorted = hrBuffer.slice().sort((a, b) => a - b);
  let mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}
function speedMedian() {
  if (speedBuffer.length === 0) return 0;
  let sorted = speedBuffer.slice().sort((a, b) => a - b);
  let mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}
const SCREEN = { WORKOUT: 0, STATUS: 1 };
let currentScreen = SCREEN.STATUS;
let started = false;

let logFile = (function() {
  let now = new Date();
  let name = "jog-" +
    now.getFullYear() +
    ("0" + (now.getMonth() + 1)).slice(-2) +
    ("0" + now.getDate()).slice(-2) + "-" +
    ("0" + now.getHours()).slice(-2) +
    ("0" + now.getMinutes()).slice(-2) +
    ("0" + now.getSeconds()).slice(-2) + ".csv";
  let f = Storage.open(name, "a");
  f.write("Timestamp,Phase,HR,Raw Speed(kph),Speed(kph),Steps,Lat,Lon\n");
  return f;
})();

function updateWorkout() {
  timeLeft--;

  // 1. Check if phase is over
  if (timeLeft <= 0) {
    phaseIdx++;
    if (phaseIdx >= phases.length) {
      finishWorkout();
      return;
    }
    timeLeft = phases[phaseIdx].dur;
    graceLeft = phases[phaseIdx].grace;
    alertMsg = ""; // Clear alerts on phase change
    Bangle.buzz(3000); // Long buzz for phase change
  }

  // 2. Heart Rate Logic (Only during Jog phases)
  if (graceLeft > 0) graceLeft--;
  let medianHR = hrMedian();
  let zone = HR_ZONES[phases[phaseIdx].zone];
  if (phases[phaseIdx].track && medianHR > 0) {
    if (medianHR > zone[1]) {
      alertMsg = "SLOWER!";
    } else if (graceLeft === 0 && medianHR < zone[0]) {
      alertMsg = "SPEED UP!";
    } else {
      alertMsg = "";
    }
  }

  // 3. Log data (including GPS coordinates)
  let now = new Date();
  let ts = now.getFullYear() + "-" +
    ("0" + (now.getMonth() + 1)).slice(-2) + "-" +
    ("0" + now.getDate()).slice(-2) + " " +
    ("0" + now.getHours()).slice(-2) + ":" +
    ("0" + now.getMinutes()).slice(-2) + ":" +
    ("0" + now.getSeconds()).slice(-2);
  let logLine = [
    ts,
    phases[phaseIdx].name,
    hr,
    speed.toFixed(2),
    speedMedian().toFixed(2),
    steps,
    lat.toFixed(6),
    lon.toFixed(6)
  ].join(",");
  logFile.write(logLine + "\n");

  if (currentScreen === SCREEN.WORKOUT) draw();
}

function updateStatus() {
  if (currentScreen === SCREEN.STATUS) drawStatus();
}

function drawStatus() {
  g.clear();

  // Title
  g.setFont("6x8", 2).setFontAlign(0, -1);
  g.drawString("DEVICE STATUS", g.getWidth() / 2, 10);

  // Divider
  g.drawLine(0, 30, g.getWidth(), 30);

  let y = 50;
  const lineH = 36;

  // GPS
  g.setFont("6x8", 2).setFontAlign(-1, -1);
  g.drawString("GPS:", 10, y);
  g.setFontAlign(1, -1);
  if (gpsFix) {
    g.setColor("#00FF00");
    g.drawString(`FIX (${gpsSats} sats)`, g.getWidth() - 10, y);
  } else {
    g.setColor("#FF4400");
    g.drawString("NO FIX", g.getWidth() - 10, y);
  }
  g.setColor("#000000");

  // Pedometer
  y += lineH;
  g.setFontAlign(-1, -1);
  g.drawString("STEPS:", 10, y);
  g.setFontAlign(1, -1);
  g.drawString(`${steps}`, g.getWidth() - 10, y);

  // Heart Rate
  y += lineH;
  g.setFontAlign(-1, -1);
  g.drawString("HR:", 10, y);
  g.setFontAlign(1, -1);
  if (hr > 0) {
    g.drawString(`${hr} bpm`, g.getWidth() - 10, y);
  } else {
    g.setColor("#888888");
    g.drawString("--", g.getWidth() - 10, y);
    g.setColor("#000000");
  }

  // Hint
  g.setFontAlign(0, 1);
  if (!started) {
    g.setFont("6x8", 2).setColor("#00FF00");
    g.drawString("TAP TO START", g.getWidth() / 2, g.getHeight() - 4);
  } else {
    g.setFont("6x8", 2).setColor("#888888");
    g.drawString("< swipe >", g.getWidth() / 2, g.getHeight() - 4);
  }
  g.setColor("#000000");
}

function draw() {
  if (currentScreen === SCREEN.STATUS) { drawStatus(); return; }
  g.clear();
  let p = phases[phaseIdx];

  // Phase Name
  g.setFont("6x8", 2).setFontAlign(0, -1);
  g.drawString(p.name.toUpperCase(), g.getWidth()/2, 10);

  // Big Timer
  g.setFont("Vector", 50).setFontAlign(0, 0);
  let mins = Math.floor(timeLeft / 60);
  let secs = timeLeft % 60;
  g.drawString(`${mins}:${secs.toString().padStart(2, '0')}`, g.getWidth()/2, g.getHeight()/2);

  // Alert Message
  if (alertMsg !== "") {
    g.setFont("Vector", 20).setFontAlign(0, 0);
    g.setColor("#FF0000"); // Bright red for warnings
    g.drawString(alertMsg, g.getWidth()/2, g.getHeight()/2 + 45);
  }
  g.setColor("#000000"); // Reset colour

  // Bottom Stats
  g.setFont("6x8", 2).setFontAlign(0, 1);
  g.drawString(`HR:${hr} kph:${speedMedian().toFixed(1)}`, g.getWidth()/2, g.getHeight() - 20);
}

function finishWorkout() {
  clearInterval(workoutInterval);
  clearInterval(statusInterval);
  Bangle.removeListener('HRM', onHRM);
  Bangle.removeListener('GPS', onGPS);
  Bangle.removeListener('step', onStep);
  Bangle.setGPSPower(0, "jogpacer");
  Bangle.setHRMPower(0, "jogpacer");
  Bangle.setOptions({ wakeOnTwist: false });
  g.clear().setFont("Vector", 20).setFontAlign(0,0).drawString("WORKOUT DONE!", g.getWidth()/2, g.getHeight()/2);
  Bangle.buzz(2000);
  setTimeout(() => Bangle.showLauncher(), 3000);
}

// Initialization
Bangle.setOptions({ wakeOnTwist: true });
Bangle.setGPSPower(1, "jogpacer");
Bangle.setHRMPower(1, "jogpacer");
function onHRM(d) {
  hr = d.bpm;
  if (hr > 0) {
    hrBuffer.push(hr);
    if (hrBuffer.length > HR_BUFFER_SIZE) hrBuffer.shift();
  }
}
function onGPS(d) {
  gpsFix = !!d.fix;
  gpsSats = d.satellites || 0;
  if (d.fix) { speed = d.speed; speedBuffer.push(speed); if (speedBuffer.length > SPEED_BUFFER_SIZE) speedBuffer.shift(); lat = d.lat; lon = d.lon; }
}
function onStep() { steps++; }
Bangle.on('HRM', onHRM);
Bangle.on('GPS', onGPS);
Bangle.on('step', onStep);

Bangle.on('touch', () => {
  if (!started) {
    started = true;
    workoutInterval = setInterval(updateWorkout, 1000);
    draw();
  }
});

Bangle.on('swipe', () => {
  currentScreen = currentScreen === SCREEN.WORKOUT ? SCREEN.STATUS : SCREEN.WORKOUT;
  Bangle.buzz(100);
  draw();
});

let workoutInterval;
let statusInterval = setInterval(updateStatus, 5000);