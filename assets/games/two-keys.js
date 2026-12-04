/* Two Keys — the brobiotics minigame (DESIGN.md §14).
   Mechanic: signal detection. Pulses for two inflammation markers travel along
   two lanes towards the sensors. Respond only when both lanes have a pulse in
   the sensors at the same time: the AND gate. A false response, or a pair that
   passes without a response, costs one of three lives.
   Fair by construction (2026-12-04): signals are spaced so that only one of them
   is in the sensors at a time, with time to react, and the speed has a ceiling. */
SynGame.register("two-keys", function (api) {
  "use strict";

  var LANES = [72, 152];          // y of the two lanes (pulse top edge)
  var SIZE = 16;                  // pulse size, two steps
  var SENSOR_X = 216, SENSOR_W = 32;
  var GATE = { x: 272, y: 96, w: 32, h: 56 };
  var IN_Y = [GATE.y + 12, GATE.y + GATE.h - 12];     // the gate's two inputs
  var OUT_Y = GATE.y + GATE.h / 2;
  var BEND_X = 258;                                    // where the wires turn towards the gate
  var MAX_SPEED = api.reduced ? 80 : 100;              // px per second
  var REACT = 0.3;                                     // seconds between two signals, at the least

  var pulses, speed, spawnIn, lives, flash, time, nextPair;

  function reset() {
    pulses = [];
    speed = api.reduced ? 36 : 56;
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
    // the next signal only reaches the sensors after this one has left them, plus time to react
    var clear = (SENSOR_W + SIZE) / speed + REACT;
    var gap = Math.max(0.9, 1.9 - time / 45) * (0.75 + Math.random() * 0.5);
    spawnIn = Math.max(clear, gap);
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
    speed = Math.min(MAX_SPEED, speed + dt * (api.reduced ? 0.5 : 1.1));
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
    }
    // every signal ends at the sensors: a single one passes without a response
    pulses = pulses.filter(function (p) { return p.x < SENSOR_X + SENSOR_W; });

    if (lives <= 0) api.end("Round over.");
  }

  // a wire: 2px wide, through the given points, square corners that always meet
  function wire(ctx, points) {
    for (var i = 1; i < points.length; i++) {
      var a = points[i - 1], b = points[i];
      var x = Math.min(a[0], b[0]) - 1, y = Math.min(a[1], b[1]) - 1;
      ctx.fillRect(x, y, Math.abs(b[0] - a[0]) + 2, Math.abs(b[1] - a[1]) + 2);
    }
  }

  // the AND gate's D shape: a flat left side and a stepped round right side, as row widths
  function gateRows(w, h) {
    var flat = w - h / 2 > 8 ? w - h / 2 : 8, rx = w - flat, ry = h / 2, rows = [];
    for (var row = 0; row < h; row += 2) {
      var t = (row + 1 - ry) / ry;
      rows.push(flat + 2 * Math.round(rx * Math.sqrt(Math.max(0, 1 - t * t)) / 2));
    }
    return rows;
  }

  function gateShape(ctx, x, y, w, h) {
    gateRows(w, h).forEach(function (rw, i) { ctx.fillRect(x, y + i * 2, rw, 2); });
  }

  // the outline: each row is hollowed out only as far as its neighbours reach, so the
  // round side stays a closed 2px line where it is steep
  function gateOutline(ctx, x, y, w, h, ink, ground) {
    var rows = gateRows(w, h), last = rows.length - 1;
    rows.forEach(function (rw, i) {
      ctx.fillStyle = ink;
      ctx.fillRect(x, y + i * 2, rw, 2);
      if (i === 0 || i === last) return;
      var inner = Math.min(rows[i - 1], rw, rows[i + 1]) - 2;
      ctx.fillStyle = ground;
      if (inner > 2) ctx.fillRect(x + 2, y + i * 2, inner - 2, 2);
    });
  }

  function draw(ctx) {
    var c = api.colours;
    ctx.fillStyle = c.ground;
    ctx.fillRect(0, 0, api.W, api.H);

    // lanes, ending at the sensors
    ctx.fillStyle = c.c;
    LANES.forEach(function (y) { ctx.fillRect(0, y + SIZE / 2 - 1, SENSOR_X, 2); });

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

    // wires from the sensors into the gate's inputs, and the gate's output
    var lit = flash && flash.ok;
    ctx.fillStyle = c.light;
    LANES.forEach(function (y, i) {
      var mid = y + SIZE / 2;
      wire(ctx, [[SENSOR_X + SENSOR_W, mid], [BEND_X, mid], [BEND_X, IN_Y[i]], [GATE.x, IN_Y[i]]]);
    });
    if (lit) ctx.fillStyle = c.a;
    wire(ctx, [[GATE.x + GATE.w - 1, OUT_Y], [api.W - 6, OUT_Y]]);

    // AND gate: filled in the accent when the response was right, outlined otherwise
    if (lit) {
      ctx.fillStyle = c.a;
      gateShape(ctx, GATE.x, GATE.y, GATE.w, GATE.h);
      ctx.fillStyle = c.ground;
    } else {
      gateOutline(ctx, GATE.x, GATE.y, GATE.w, GATE.h, c.light, c.ground);
      ctx.fillStyle = c.light;
    }
    ctx.fillText("AND", GATE.x + 4, OUT_Y - 6);

    // a wrong response: the sensors flash in the mid tone
    if (flash && !flash.ok) {
      ctx.fillStyle = c.b;
      LANES.forEach(function (y) { ctx.fillRect(SENSOR_X + 4, y - 4, SENSOR_W - 8, SIZE + 8); });
    }

    // pulses: marker 1 a full square, marker 2 a square with a hole (never colour alone)
    pulses.forEach(function (p) {
      var x = Math.round(p.x), y = LANES[p.lane];
      ctx.fillStyle = p.lane === 0 ? c.a : c.b;
      ctx.fillRect(x, y, SIZE, SIZE);
      if (p.lane === 1) { ctx.fillStyle = c.ground; ctx.fillRect(x + 6, y + 6, 4, 4); }
    });

    // lives: three cells, top right
    ctx.lineWidth = 1;
    for (var i = 0; i < 3; i++) {
      var x = api.W - 16 - i * 12;
      if (i < lives) { ctx.fillStyle = c.light; ctx.fillRect(x, 8, 8, 8); }
      else { ctx.strokeStyle = c.light; ctx.strokeRect(x + 0.5, 8.5, 7, 7); }   // a lost life: outline only
    }
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the fairness test (DESIGN.md §14)
    _state: function () { return { pulses: pulses, speed: speed, lives: lives }; }
  };
});
