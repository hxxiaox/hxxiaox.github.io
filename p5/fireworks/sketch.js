const palettes = {
  Spring: ["orange", "yellowgreen", "cornsilk", "lightblue", "lightsalmon"],
  Summer: ["gold", "orangered", "green", "dodgerblue", "darkgreen"],
  Fall:   ["olivedrab", "wheat", "peru", "firebrick", "goldenrod"],
  Winter: ["thistle", "beige", "lightcyan", "lightpink", "powderblue"]
};

let theme, bgCol, bgRGB, hintCol;
let paletteSelect, fadeSlider, bgSelect, sizeSlider, swFactorSlider, frSlider;
let glowCheckbox, glowSlider;
let minCountSlider, maxCountSlider, soundCheckbox, volumeSlider;
let uiContainer, toggleButton, autoButton, cnv;
let autoPlay = false;
let nextAutoAt = 0;

let rockets = [];
let sparks = [];
let pendingLaunches = [];
let lastLaunch = 0;
let launchCooldown = 170;
let audioCtx, masterGain, noiseBuffer;

const GRAVITY = 0.22;          // px / frame^2 (at 60fps)
const LAUNCH_INTERVAL = 170;   // ms between rockets while holding
const MAX_ROCKETS = 36;
const MAX_SPARKS = 800;

function setup() {
  cnv = createCanvas(windowWidth, windowHeight);
  angleMode(DEGREES);
  noStroke();

  theme = palettes.Spring;
  setBackgroundColor("black");
  buildUI();
  frameRate(frSlider.value());
  background(bgCol);
}

function setBackgroundColor(name) {
  bgCol = color(name);
  bgRGB = [red(bgCol), green(bgCol), blue(bgCol)];
  hintCol = (bgRGB[0] + bgRGB[1] + bgRGB[2]) / 3 < 128 ? 255 : 0;
}

function buildUI() {
  uiContainer = createDiv("").id("ui-container");
  // Force the panel above the full-screen canvas, so it stays
  // visible even without the original style.css positioning.
  uiContainer.style("position", "fixed");
  uiContainer.style("left", "16px");
  uiContainer.style("top", "56px");
  uiContainer.style("z-index", "10");
  uiContainer.hide();

  let uiOpen = false;
  toggleButton = createButton("Settings").id("toggle-button");
  toggleButton.style("position", "fixed");
  toggleButton.style("left", "16px");
  toggleButton.style("top", "16px");
  toggleButton.style("z-index", "11");
  toggleButton.mousePressed(() => {
    uiOpen = !uiOpen;
    if (uiOpen) uiContainer.show(); else uiContainer.hide();
    toggleButton.html(uiOpen ? "Hide" : "Settings");
  });

  autoButton = createButton("Auto Play").id("auto-button");
  autoButton.style("position", "fixed");
  autoButton.style("left", "118px");
  autoButton.style("top", "16px");
  autoButton.style("z-index", "11");
  autoButton.mousePressed(() => {
    autoPlay = !autoPlay;
    autoButton.html(autoPlay ? "Stop Auto" : "Auto Play");
    if (autoPlay) {
      ensureAudio();
      nextAutoAt = millis();   // first burst right away
    }
  });

  paletteSelect = createSelect().class("ui-select");
  for (let p in palettes) paletteSelect.option(p);
  paletteSelect.changed(() => theme = palettes[paletteSelect.value()]);
  addControl("Palette: ", paletteSelect);

  fadeSlider = createSlider(0, 100, 20, 10).class("ui-slider");
  addControl("Fade Rate: ", fadeSlider);

  bgSelect = createSelect().class("ui-select");
  ["black", "Gainsboro", "azure", "grey"].forEach(opt => bgSelect.option(opt));
  bgSelect.changed(() => setBackgroundColor(bgSelect.value()));
  addControl("Background: ", bgSelect);

  sizeSlider = createSlider(50, 300, 120, 5).class("ui-slider");
  addControl("Size: ", sizeSlider);

  swFactorSlider = createSlider(0.1, 0.5, 0.2, 0.05).class("ui-slider");
  addControl("Stroke Weight: ", swFactorSlider);

  frSlider = createSlider(6, 60, 12, 2).class("ui-slider");
  frSlider.input(() => frameRate(frSlider.value()));
  addControl("FrameRate: ", frSlider);

  // Fireworks per click: each click launches a random count
  // between Min and Max (set both the same for a fixed count).
  minCountSlider = createSlider(1, 12, 1, 1).class("ui-slider");
  addControl("Min per Click: ", minCountSlider);

  maxCountSlider = createSlider(1, 12, 3, 1).class("ui-slider");
  addControl("Max per Click: ", maxCountSlider);

  // Sound: checkbox + volume on one row
  let soundGroup = createDiv().class("ui-row");
  soundGroup.child(createSpan("Sound: ").class("ui-label"));
  soundCheckbox = createCheckbox("", true).class("ui-checkbox");
  soundGroup.child(soundCheckbox);
  volumeSlider = createSlider(0, 100, 60, 5).class("ui-slider");
  volumeSlider.input(() => {
    if (masterGain) masterGain.gain.value = volumeSlider.value() / 100 * 0.9;
  });
  soundGroup.child(volumeSlider);
  soundCheckbox.changed(() => {
    if (soundCheckbox.checked()) volumeSlider.show(); else volumeSlider.hide();
  });
  uiContainer.child(soundGroup);
  uiContainer.child(createP(""));

  // Glow: checkbox + intensity on one row
  let glowGroup = createDiv().class("ui-row");
  glowGroup.child(createSpan("Glow: ").class("ui-label"));
  glowCheckbox = createCheckbox("", true).class("ui-checkbox");
  glowGroup.child(glowCheckbox);
  glowSlider = createSlider(0, 100, 80, 20).class("ui-slider");
  glowGroup.child(glowSlider);
  glowCheckbox.changed(() => {
    if (glowCheckbox.checked()) glowSlider.show(); else glowSlider.hide();
  });
  uiContainer.child(glowGroup);
}

function addControl(label, control) {
  uiContainer.child(createSpan(label).class("ui-label"));
  uiContainer.child(control);
  uiContainer.child(createP(""));
}

function draw() {
  background(bgRGB[0], bgRGB[1], bgRGB[2], fadeSlider.value());
  drawHint();

  // Normalize physics to 60fps so the FrameRate slider
  // changes the choppiness, not the rocket speed.
  let dt = min(deltaTime, 50) / 16.6667;

  if (mouseIsPressed) tryLaunch(mouseX, mouseY);

  // Auto Play: bursts at random positions, random intervals.
  if (autoPlay && millis() >= nextAutoAt) {
    launchBurst(random(width * 0.08, width * 0.92),
                random(height * 0.12, height * 0.55));
    nextAutoAt = millis() + random(500, 1400);
  }

  // Staggered launches from a multi-firework click
  for (let i = pendingLaunches.length - 1; i >= 0; i--) {
    if (millis() >= pendingLaunches[i].at) {
      launchRocket(pendingLaunches[i].x, pendingLaunches[i].y);
      pendingLaunches.splice(i, 1);
    }
  }

  updateRockets(dt);
  updateSparks(dt);
}

function drawHint() {
  push();
  noStroke();
  fill(hintCol);
  textSize(16);
  textAlign(RIGHT);
  text("Click & hold to launch fireworks", windowWidth * 0.95, 28);
  pop();
}

// ---------- Rockets ----------

function pointerOnCanvas() {
  return document.elementFromPoint(mouseX, mouseY) === cnv.elt;
}

function mousePressed() {
  tryLaunch(mouseX, mouseY);
}

function tryLaunch(x, y) {
  if (millis() - lastLaunch < launchCooldown) return;
  if (!pointerOnCanvas()) return;   // don't launch while using Settings
  lastLaunch = millis();
  ensureAudio();
  launchBurst(x, y);
}

function launchBurst(x, y) {
  let lo = min(minCountSlider.value(), maxCountSlider.value());
  let hi = max(minCountSlider.value(), maxCountSlider.value());
  let count = floor(random(lo, hi + 1));
  // Holding repeats more slowly when each burst is bigger.
  launchCooldown = LAUNCH_INTERVAL + (count - 1) * 110;

  let delay = 0;
  for (let i = 0; i < count; i++) {
    pendingLaunches.push({
      at: millis() + delay,
      x: x + (i === 0 ? 0 : random(-85, 85)),
      y: y + (i === 0 ? 0 : random(-55, 35))
    });
    delay += random(55, 120);
  }
}

function launchRocket(targetX, targetY) {
  if (rockets.length >= MAX_ROCKETS) return;
  playLaunchSound();

  targetX = constrain(targetX, 30, width - 30);
  targetY = constrain(targetY, 50, height - 140);

  let startX = constrain(targetX + random(-50, 50), 20, width - 20);
  let startY = height + 28;   // start off-screen: no visible launch dot
  let rise = startY - targetY;

  // Pick the launch speed so gravity brings the rocket
  // to rest exactly at the clicked height.
  let vy = -sqrt(2 * GRAVITY * rise);
  let flightFrames = -vy / GRAVITY;

  rockets.push({
    x: startX, y: startY,
    px: startX, py: startY,
    vx: (targetX - startX) / flightFrames,
    vy: vy,
    targetY: targetY,
    col: random(theme),
    wobble: random(360)
  });

  // A few low sparks skimming sideways at the ground,
  // spread out so the launch point doesn't read as one dot.
  for (let i = 0; i < 5; i++) {
    addSpark(startX + random(-14, 14), height - 2,
             random(-2.2, 2.2), random(-0.9, -0.2),
             random(theme), random(10, 20));
  }
}

function updateRockets(dt) {
  for (let i = rockets.length - 1; i >= 0; i--) {
    let r = rockets[i];
    r.px = r.x;
    r.py = r.y;

    r.vy += GRAVITY * dt;
    r.wobble += 9 * dt;
    r.x += (r.vx + sin(r.wobble) * 0.25) * dt;
    r.y += r.vy * dt;

    // The rising line: one segment per frame, the fade
    // background turns the segments into a trailing line.
    // It fades in over the first stretch of the climb so the
    // launch point isn't a hard segment endpoint, and the head
    // is a soft flickering glow instead of a solid white dot.
    let fadeIn = constrain((height - r.y) / 110, 0, 1);
    let c = color(r.col);
    push();
    applyGlow(r.col);
    stroke(red(c), green(c), blue(c), 230 * fadeIn);
    strokeWeight(2.5 * (0.35 + 0.65 * fadeIn));
    strokeCap(ROUND);
    line(r.px, r.py, r.x, r.y);
    noStroke();
    fill(red(c), green(c), blue(c), 70 * fadeIn);
    circle(r.x, r.y, random(11, 15));            // halo
    fill(255, 238, 205, 150 * fadeIn);
    circle(r.x, r.y, random(2, 3.4));            // flickering core
    pop();
    resetGlow();

    // Sparks shed along the path (more when moving fast)
    let steps = constrain(ceil(dist(r.px, r.py, r.x, r.y) / 22), 1, 4);
    for (let s = 0; s < steps; s++) {
      let t = s / steps;
      addSpark(lerp(r.px, r.x, t), lerp(r.py, r.y, t),
               random(-0.4, 0.4), random(0.2, 1.0),
               r.col, random(16, 30));
    }

    if (r.y <= r.targetY || r.vy >= -0.4) {
      explode(r);
      rockets.splice(i, 1);
    }
  }
}

function explode(r) {
  drawFlower(r.x, r.targetY, r.col);
  playExplodeSound();
  for (let i = 0; i < 48; i++) {
    let a = random(360);
    let sp = random(1.2, 1.8);
    addSpark(r.x, r.targetY, cos(a) * sp, sin(a) * sp,
             random(theme), random(28, 42));
  }
}

// ---------- Sparks ----------

function addSpark(x, y, vx, vy, col, life) {
  if (sparks.length >= MAX_SPARKS) return;
  sparks.push({ x, y, vx, vy, col, life, maxLife: life });
}

function updateSparks(dt) {
  push();
  strokeCap(ROUND);
  for (let i = sparks.length - 1; i >= 0; i--) {
    let s = sparks[i];
    s.vy += 0.045 * dt;
    s.x += s.vx * dt;
    s.y += s.vy * dt;
    s.life -= dt;

    if (s.life <= 0) {
      sparks.splice(i, 1);
      continue;
    }
    drawingContext.globalAlpha = s.life / s.maxLife;
    stroke(s.col);
    strokeWeight(2);
    point(s.x, s.y);
  }
  drawingContext.globalAlpha = 1;
  pop();
}

// ---------- Sound (synthesized, no audio files) ----------

function ensureAudio() {
  if (!soundCheckbox.checked()) return;
  if (!audioCtx) {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    let comp = audioCtx.createDynamicsCompressor();
    comp.connect(audioCtx.destination);
    masterGain = audioCtx.createGain();
    masterGain.connect(comp);

    // One second of white noise, reused by every sound.
    noiseBuffer = audioCtx.createBuffer(1, audioCtx.sampleRate, audioCtx.sampleRate);
    let data = noiseBuffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  if (audioCtx.state === "suspended") audioCtx.resume();
  masterGain.gain.value = volumeSlider.value() / 100 * 0.9;
}

function noiseSource() {
  let src = audioCtx.createBufferSource();
  src.buffer = noiseBuffer;
  src.loop = true;
  return src;
}

// Rising whoosh as the rocket climbs.
function playLaunchSound() {
  if (!audioCtx || !soundCheckbox.checked()) return;
  let t = audioCtx.currentTime;
  let src = noiseSource();
  let filter = audioCtx.createBiquadFilter();
  filter.type = "bandpass";
  filter.Q.value = 2.5;
  filter.frequency.setValueAtTime(random(350, 500), t);
  filter.frequency.exponentialRampToValueAtTime(random(1600, 2200), t + 0.38);
  let gain = audioCtx.createGain();
  gain.gain.setValueAtTime(0, t);
  gain.gain.linearRampToValueAtTime(0.1, t + 0.06);
  gain.gain.exponentialRampToValueAtTime(0.001, t + 0.42);
  src.connect(filter);
  filter.connect(gain);
  gain.connect(masterGain);
  src.start(t, random(0.5));
  src.stop(t + 0.45);
}

// Low thump + noise burst + a few crackles as it opens.
function playExplodeSound() {
  if (!audioCtx || !soundCheckbox.checked()) return;
  let t = audioCtx.currentTime;

  let osc = audioCtx.createOscillator();
  osc.type = "sine";
  osc.frequency.setValueAtTime(random(115, 140), t);
  osc.frequency.exponentialRampToValueAtTime(42, t + 0.5);
  let oscGain = audioCtx.createGain();
  oscGain.gain.setValueAtTime(0.45, t);
  oscGain.gain.exponentialRampToValueAtTime(0.001, t + 0.55);
  osc.connect(oscGain);
  oscGain.connect(masterGain);
  osc.start(t);
  osc.stop(t + 0.6);

  let src = noiseSource();
  let filter = audioCtx.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.setValueAtTime(1000, t);
  filter.frequency.exponentialRampToValueAtTime(180, t + 0.4);
  let gain = audioCtx.createGain();
  gain.gain.setValueAtTime(0.32, t);
  gain.gain.exponentialRampToValueAtTime(0.001, t + 0.42);
  src.connect(filter);
  filter.connect(gain);
  gain.connect(masterGain);
  src.start(t, random(0.5));
  src.stop(t + 0.45);

  for (let i = 0; i < 9; i++) {
    let ct = t + random(0.06, 0.55);
    let tick = noiseSource();
    let bp = audioCtx.createBiquadFilter();
    bp.type = "bandpass";
    bp.frequency.value = random(1800, 3600);
    bp.Q.value = 6;
    let tg = audioCtx.createGain();
    tg.gain.setValueAtTime(random(0.03, 0.08), ct);
    tg.gain.exponentialRampToValueAtTime(0.001, ct + 0.035);
    tick.connect(bp);
    bp.connect(tg);
    tg.connect(masterGain);
    tick.start(ct, random(0.8));
    tick.stop(ct + 0.05);
  }
}

// ---------- Flower (your original, unchanged shapes) ----------

function applyGlow(colName) {
  if (!glowCheckbox.checked()) {
    drawingContext.shadowBlur = 0;
    return;
  }
  let glowVal = glowSlider.value();               // 0-100
  let c = color(colName);
  drawingContext.shadowBlur = map(glowVal, 0, 100, 8, 42);
  drawingContext.shadowColor =
    `rgba(${red(c)}, ${green(c)}, ${blue(c)}, ${map(glowVal, 0, 100, 0.55, 1)})`;
}

function resetGlow() {
  drawingContext.setLineDash([]);
  drawingContext.shadowBlur = 0;
}

function drawFlower(x, y, strokeCol) {
  push();
  translate(x, y);
  if (!strokeCol) strokeCol = random(theme);
  stroke(strokeCol);
  applyGlow(strokeCol);

  let maxSize = sizeSlider.value();
  let size = random(maxSize * 0.5, maxSize);
  let sw = size * swFactorSlider.value();
  let styleType = random() < 0.5 ? "A" : "B";

  if (styleType === "A") {
    let dc1 = random(1, 8), dc2 = random(8, 22),
        dc3 = random(1, 8), dc4 = random(8, 22);
    drawingContext.setLineDash([dc1 * (sw / 50), dc2, dc3, dc4]);
    strokeCap(SQUARE);
    strokeWeight(size * random(0.1, 0.35));
    noFill();
    circle(0, 0, size);

    strokeWeight(size / random(10, 18));
    drawingContext.setLineDash([1, size / 50 * dc2, dc1 / 2, size / 50 * dc2]);
    strokeCap(ROUND);
    circle(0, 0, size * random(0.25, 0.8));
  } else {
    strokeWeight(size / 10);
    drawingContext.setLineDash([1, sw * random(0.5, 1.2)]);
    strokeCap(ROUND);
    noFill();
    circle(0, 0, size * random(0.5, 0.8));

    noStroke();
    fill(random(theme));
    circle(0, 0, size / 5);
  }

  resetGlow();
  pop();
}

function windowResized() {
  resizeCanvas(windowWidth, windowHeight);
  background(bgCol);
}
