/* Bloom — the PhyCoVi minigame (DESIGN.md §14).
   Mechanic: steering a growing chain. A chain of Vibrio cells collects light
   and CO2 from the algae culture and grows with every particle. Hitting the
   wall or the chain itself ends the round. */
SynGame.register("bloom", function (api) {
  "use strict";

  var CELL = 16, COLS = 19, ROWS = 12;                 // 304 × 192, inset from the canvas edge (2026-12-04)
  var OX = (api.W - COLS * CELL) / 2, OY = 8;
  var DIRS = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
  var SWIPES = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
  var chain, dir, queued, food, tick, wait;

  function place() {
    var free = [];
    for (var r = 0; r < ROWS; r++)
      for (var c = 0; c < COLS; c++)
        if (!chain.some(function (p) { return p[0] === c && p[1] === r; })) free.push([c, r]);
    if (!free.length) { food = null; api.end("The culture is full."); return; }
    var f = free[Math.floor(Math.random() * free.length)];
    food = { c: f[0], r: f[1], kind: Math.random() < 0.5 ? "light" : "co2" };
  }

  function reset() {
    chain = [[6, 6], [5, 6], [4, 6]];
    dir = [1, 0];
    queued = null;
    tick = api.reduced ? 0.2 : 0.14;
    wait = tick;
    place();
  }

  function turn(d) {
    if (d && !(d[0] === -dir[0] && d[1] === -dir[1])) queued = d;
  }

  function update(dt, input) {
    input.events.forEach(function (e) {
      if (e.type === "key") turn(DIRS[e.key]);
      if (e.type === "swipe") turn(SWIPES[e.dir]);
      if (e.type === "tap") {                      // tap left or right of the head to turn that way
        var head = chain[0], hx = OX + head[0] * CELL + 8, hy = OY + head[1] * CELL + 8;
        var dx = e.x - hx, dy = e.y - hy;
        turn(dir[0] ? (dy < 0 ? [0, -1] : [0, 1]) : (dx < 0 ? [-1, 0] : [1, 0]));
      }
    });
    wait -= dt;
    if (wait > 0) return;
    wait = tick;
    if (queued) { dir = queued; queued = null; }
    var head = [chain[0][0] + dir[0], chain[0][1] + dir[1]];
    var out = head[0] < 0 || head[0] >= COLS || head[1] < 0 || head[1] >= ROWS;
    var self = chain.some(function (p) { return p[0] === head[0] && p[1] === head[1]; });
    if (out || self) { api.end(out ? "The chain hit the wall." : "The chain hit itself."); return; }
    chain.unshift(head);
    if (food && head[0] === food.c && head[1] === food.r) {
      api.addScore(1);
      tick = Math.max(0.07, tick - 0.003);
      place();
    } else {
      chain.pop();
    }
  }

  function draw(ctx) {
    var col = api.colours;
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, api.H);
    ctx.strokeStyle = col.c;
    ctx.lineWidth = 1;
    ctx.strokeRect(OX - 1.5, OY - 1.5, COLS * CELL + 3, ROWS * CELL + 3);

    // food: light is a square sun with rays, CO2 a small ring
    var fx = food ? OX + food.c * CELL : 0, fy = food ? OY + food.r * CELL : 0;
    ctx.fillStyle = col.a;
    if (!food) {
      // nothing left to collect
    } else if (food.kind === "light") {
      ctx.fillRect(fx + 5, fy + 5, 6, 6);
      ctx.fillRect(fx + 7, fy + 1, 2, 2); ctx.fillRect(fx + 7, fy + 13, 2, 2);
      ctx.fillRect(fx + 1, fy + 7, 2, 2); ctx.fillRect(fx + 13, fy + 7, 2, 2);
    } else {
      ctx.strokeStyle = col.a;
      ctx.strokeRect(fx + 4.5, fy + 4.5, 7, 7);
    }

    chain.forEach(function (p, i) {
      ctx.fillStyle = i === 0 ? col.light : col.b;
      ctx.fillRect(OX + p[0] * CELL + 1, OY + p[1] * CELL + 1, CELL - 2, CELL - 2);
    });

    ctx.font = col.font;
    ctx.textBaseline = "top";
    ctx.fillStyle = col.light;
    ctx.fillText("CELLS " + chain.length, OX, OY + ROWS * CELL + 12);
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the fairness test (DESIGN.md §14)
    _state: function () { return { chain: chain, food: food, dir: dir }; }
  };
});
