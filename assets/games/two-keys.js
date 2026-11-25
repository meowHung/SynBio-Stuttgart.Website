/* Two Keys — the brobiotics minigame (DESIGN.md §14).
   Mechanic: signal detection. Pulses for two inflammation markers travel along
   two lanes towards the sensors. Respond only when both lanes have a pulse in
   the sensors at the same time: the AND gate. A false response, or a pair that
   passes without a response, costs one of three lives. */
SynGame.register("two-keys", function (api) {
  "use strict";

  var LANES = [72, 152];          // y of the two lanes (pulse top edge)
  var SIZE = 16;                  // pulse size, two steps
  var SENSOR_X = 216, SENSOR_W = 32;
  var GATE = { x: 272, y: 96, w: 32, h: 56 };

  var pulses, speed, spawnIn, lives, flash, time, nextPair;

  function reset() {
    pulses = [];
    speed = api.reduced ? 36 : 56;          // px per second
    spawnIn = 0.6;
    lives = 3;
    flash = null;
    time = 0;
    nextPair = 1;
  }

  function spawn() {
    var r = Math.random();
    if (r < 0.45) {
      var id = nextPair++;
      pulses.push({ lane: 0, x: -SIZE, pair: id });
      pulses.push({ lane: 1, x: -SIZE, pair: id });
    } else {
      pulses.push({ lane: r < 0.72 ? 0 : 1, x: -SIZE, pair: 0 });
    }
    var gap = Math.max(0.9, 1.9 - time / 45);
    spawnIn = gap * (0.75 + Math.random() * 0.5);
  }

  function inSensor(p) { return p.x + SIZE > SENSOR_X && p.x < SENSOR_X + SENSOR_W; }

  function respond() {
    var here = pulses.filter(inSensor);
    var both = here.some(function (p) { return p.lane === 0; }) &&
               here.some(function (p) { return p.lane === 1; });
    pulses = pulses.filter(function (p) { return !inSensor(p); });
    if (both) {
      api.addScore(1);
      flash = { ok: true, t: 0.35 };
    } else {
      lives -= 1;
      flash = { ok: false, t: 0.35 };
    }
  }

  function update(dt, input) {
    time += dt;
    speed += dt * (api.reduced ? 0.5 : 1.1);
    if (flash) { flash.t -= dt; if (flash.t <= 0) flash = null; }

    spawnIn -= dt;
    if (spawnIn <= 0) spawn();
    pulses.forEach(function (p) { p.x += speed * dt; });

    var pressed = input.events.some(function (e) {
      return e.type === "tap" || (e.type === "key" && (e.key === " " || e.key === "Enter"));
    });
    if (pressed) respond();

    // a pair that leaves the sensors unanswered is a missed detection
    var missed = {};
    pulses.forEach(function (p) {
      if (p.pair && p.x >= SENSOR_X + SENSOR_W) missed[p.pair] = true;
    });
    var ids = Object.keys(missed);
    if (ids.length) {
      lives -= ids.length;
      flash = { ok: false, t: 0.35 };
      pulses = pulses.filter(function (p) { return !missed[p.pair]; });
    }
    pulses = pulses.filter(function (p) { return p.x < api.W; });

    if (lives <= 0) api.end("Round over.");
  }

  function draw(ctx) {
    var c = api.colours;
    ctx.fillStyle = c.ground;
    ctx.fillRect(0, 0, api.W, api.H);

    // lanes
    ctx.fillStyle = c.c;
    LANES.forEach(function (y) { ctx.fillRect(0, y + SIZE / 2 - 1, SENSOR_X + SENSOR_W, 2); });

    // labels
    ctx.font = c.font;
    ctx.fillStyle = c.light;
    ctx.textBaseline = "top";
    ctx.fillText("MARKER 1", 8, LANES[0] - 18);
    ctx.fillText("MARKER 2", 8, LANES[1] - 18);

    // sensors: two outlined boxes
    ctx.strokeStyle = c.light;
    ctx.lineWidth = 2;
    LANES.forEach(function (y) { ctx.strokeRect(SENSOR_X + 1, y - 7, SENSOR_W - 2, SIZE + 14); });

    // wires from the sensors into the gate
    ctx.fillStyle = c.light;
    ctx.fillRect(SENSOR_X + SENSOR_W, LANES[0] + 7, 8, 2);
    ctx.fillRect(SENSOR_X + SENSOR_W + 6, LANES[0] + 7, 2, GATE.y - LANES[0] - 7);
    ctx.fillRect(SENSOR_X + SENSOR_W, LANES[1] + 7, 8, 2);
    ctx.fillRect(SENSOR_X + SENSOR_W + 6, GATE.y + GATE.h, 2, LANES[1] + 9 - GATE.y - GATE.h);
    ctx.fillRect(SENSOR_X + SENSOR_W + 6, GATE.y + 8, GATE.x - SENSOR_X - SENSOR_W - 6, 2);
    ctx.fillRect(SENSOR_X + SENSOR_W + 6, GATE.y + GATE.h - 10, GATE.x - SENSOR_X - SENSOR_W - 6, 2);

    // AND gate: lights up in the accent when the response was right
    if (flash && flash.ok) {
      ctx.fillStyle = c.a;
      ctx.fillRect(GATE.x, GATE.y, GATE.w, GATE.h);
      ctx.fillStyle = c.ground;
    } else {
      ctx.strokeStyle = c.light;
      ctx.strokeRect(GATE.x + 1, GATE.y + 1, GATE.w - 2, GATE.h - 2);
      ctx.fillStyle = c.light;
    }
    ctx.fillText("AND", GATE.x + 6, GATE.y + 22);

    // a wrong response: the sensors flash in the mid tone
    if (flash && !flash.ok) {
      ctx.fillStyle = c.b;
      LANES.forEach(function (y) { ctx.fillRect(SENSOR_X + 4, y - 4, SENSOR_W - 8, SIZE + 8); });
    }

    // pulses
    pulses.forEach(function (p) {
      ctx.fillStyle = p.lane === 0 ? c.a : c.b;
      ctx.fillRect(Math.round(p.x), LANES[p.lane], SIZE, SIZE);
    });

    // lives: three cells, top right
    ctx.lineWidth = 1;
    for (var i = 0; i < 3; i++) {
      var x = api.W - 16 - i * 12;
      if (i < lives) { ctx.fillStyle = c.light; ctx.fillRect(x, 8, 8, 8); }
      else { ctx.strokeStyle = c.light; ctx.strokeRect(x + 0.5, 8.5, 7, 7); }   // a lost life: outline only
    }
  }

  return { reset: reset, update: update, draw: draw };
});
