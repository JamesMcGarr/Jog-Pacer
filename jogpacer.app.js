const Storage = require("Storage");
const HR_LOW = 146;
const HR_HIGH = 164;

// Workout Phases: duration (seconds), shouldTrackHR (bool), name
const phases = [
  { dur: 300,  track: true,  name: "Warmup Jog" },
  { dur: 300,  track: false, name: "Rest" },
  { dur: 1200, track: true,  name: "Main Jog" },
  { dur: 300,  track: false, name: "Rest" },
  { dur: 750,  track: true,  name: "Final Jog" }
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
let currentScreen = 0; // 0 = workout, 1 = device status

let logFile = Storage.open("workout.csv", "a");
// Write header with GPS columns
if (logFile.getLength() === 0) {
  logFile.write("Timestamp,Phase,HR,Speed,Steps,Lat,Lon\n");
}

function update() {
  timeLeft--;

  // 1. Check if phase is over
  if (timeLeft <= 0) {
    phaseIdx++;
    if (phaseIdx >= phases.length) {
      finishWorkout();
      return;
    }
    timeLeft = phases[phaseIdx].dur;
    alertMsg = ""; // Clear alerts on phase change
    Bangle.buzz(3000); // Long buzz for phase change
  }

  // 2. Heart Rate Logic (Only during Jog phases)
  if (phases[phaseIdx].track && hr > 0) {
    if (hr < HR_LOW) {
      alertMsg = "SPEED UP!";
      Bangle.buzz(200); // 1 buzz: Speed up!
    } else if (hr > HR_HIGH) {
      alertMsg = "SLOWER!";
      Bangle.buzz(200).then(() => setTimeout(() => Bangle.buzz(200), 100)); // 2 buzzes: Slow down!
    } else {
      alertMsg = ""; // No alerts during rest
    }
  }

  // 3. Log data (including GPS coordinates)
  let logLine = [
    Date.now(), 
    phases[phaseIdx].name, 
    hr, 
    speed.toFixed(2), 
    steps, 
    lat.toFixed(6), // Latitude
    lon.toFixed(6)  // Longitude
  ].join(",");
  logFile.write(logLine + "\n");

  draw();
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
  g.setFont("6x8", 1).setFontAlign(0, 1);
  g.setColor("#888888");
  g.drawString("< swipe to return >", g.getWidth() / 2, g.getHeight() - 4);
  g.setColor("#000000");
}

function draw() {
  if (currentScreen === 1) { drawStatus(); return; }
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
  g.drawString(`HR:${hr} Spd:${speed.toFixed(1)}`, g.getWidth()/2, g.getHeight() - 20);
}

function finishWorkout() {
  clearInterval(interval);
  Bangle.removeListener('HRM', onHRM);
  Bangle.removeListener('GPS', onGPS);
  Bangle.removeListener('step', onStep);
  Bangle.setGPSPower(0, "jogpacer");
  Bangle.setHRMPower(0, "jogpacer");
  g.clear().setFont("Vector", 20).setFontAlign(0,0).drawString("WORKOUT DONE!", g.getWidth()/2, g.getHeight()/2);
  Bangle.buzz(2000);
  setTimeout(() => Bangle.showLauncher(), 3000);
}

// Initialization
Bangle.setGPSPower(1, "jogpacer");
Bangle.setHRMPower(1, "jogpacer");
function onHRM(d) { hr = d.bpm; }
function onGPS(d) {
  gpsFix = !!d.fix;
  gpsSats = d.satellites || 0;
  if (d.fix) { speed = d.speed; lat = d.lat; lon = d.lon; }
}
function onStep() { steps++; }
Bangle.on('HRM', onHRM);
Bangle.on('GPS', onGPS);
Bangle.on('step', onStep);

Bangle.on('swipe', () => {
  currentScreen = currentScreen === 0 ? 1 : 0;
  draw();
});

let interval = setInterval(update, 1000);