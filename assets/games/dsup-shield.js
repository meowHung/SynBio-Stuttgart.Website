/* Dsup Shield — the TardiSun minigame (DESIGN.md §14).
   Mechanic: turn a shield to block. UV rays come from four sides towards the
   tardigrade. Point the Dsup shield at the incoming ray; every blocked ray
   counts, every hit costs one of three lives.
   Fair by construction (2026-12-04): rays from every side start just outside the
   playfield, a ray from another side than the one before arrives at least 0.4 s
   after it (time to turn), and the speed has a ceiling. */
SynGame.register("dsup-shield", function (api) {
  "use strict";

  var CX = api.W / 2, CY = api.H / 2, R = 36;
  var SIDES = { up: [0, -1], right: [1, 0], down: [0, 1], left: [-1, 0] };
  var KEYMAP = { ArrowUp: "up", ArrowRight: "right", ArrowDown: "down", ArrowLeft: "left" };
  var TURN = 0.4, MAX_SPEED = api.reduced ? 70 : 130;
  var rays, side, lives, speed, spawnIn, time, hit;

  function reset() {
    rays = [];
    side = "up";
    lives = 3;
    speed = api.reduced ? 40 : 60;
    spawnIn = 0.8;
    time = 0;
    hit = 0;
  }

  function spawn() {
    var names = Object.keys(SIDES), s = names[Math.floor(Math.random() * 4)], d = SIDES[s];
    var dist = (d[0] ? api.W : api.H) / 2 + 12;            // just outside the playfield on every side
    var last = rays[rays.length - 1];
    if (last) {                                            // all rays move at one speed: distance is time
      var gap = last.side === s ? 20 : TURN * speed;
      dist = Math.max(dist, last.dist + gap);
    }
    rays.push({ side: s, dist: dist, d: d });
    spawnIn = Math.max(0.45, 1.3 - time / 50) * (0.8 + Math.random() * 0.4);
  }

  function update(dt, input) {
    time += dt;
    speed = Math.min(MAX_SPEED, speed + dt * (api.reduced ? 0.6 : 1.2));
    if (hit > 0) hit -= dt;
    input.events.forEach(function (e) {
      if (e.type === "key" && KEYMAP[e.key]) side = KEYMAP[e.key];
      if (e.type === "swipe") side = e.dir;
      if (e.type === "tap") {
        var dx = e.x - CX, dy = e.y - CY;
        side = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : (dy > 0 ? "down" : "up");
      }
    });
    spawnIn -= dt;
    if (spawnIn <= 0) spawn();
    rays.forEach(function (ray) { ray.dist -= speed * dt; });
    rays = rays.filter(function (ray) {
      if (ray.dist > R + 6) return true;
      if (ray.side === side) api.addScore(1);
      else { lives -= 1; hit = 0.3; }
      return false;
    });
    if (lives <= 0) api.end("Too much UV.");
  }

  function draw(ctx) {
    var col = api.colours;
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, api.H);

    // rays: short bars travelling to the centre
    ctx.fillStyle = col.a;
    rays.forEach(function (ray) {
      var x = CX + ray.d[0] * ray.dist, y = CY + ray.d[1] * ray.dist;
      if (ray.d[0]) ctx.fillRect(x - 12, y - 4, 24, 8); else ctx.fillRect(x - 4, y - 12, 8, 24);
    });

    // the tardigrade: a pixel body with six legs
    ctx.fillStyle = hit > 0 ? col.b : col.light;
    ctx.fillRect(CX - 16, CY - 10, 32, 20);
    ctx.fillRect(CX - 20, CY - 6, 4, 12);
    [-12, 0, 12].forEach(function (x) {
      ctx.fillRect(CX + x - 2, CY + 10, 4, 6);
      ctx.fillRect(CX + x - 2, CY - 16, 4, 6);
    });
    ctx.fillStyle = col.ground;
    ctx.fillRect(CX - 12, CY - 4, 4, 4);

    // the shield
    var d = SIDES[side];
    ctx.fillStyle = col.c;
    if (d[0]) ctx.fillRect(CX + d[0] * R - 4, CY - 24, 8, 48); else ctx.fillRect(CX - 24, CY + d[1] * R - 4, 48, 8);

    for (var i = 0; i < 3; i++) {
      var x = api.W - 16 - i * 12;
      if (i < lives) { ctx.fillStyle = col.light; ctx.fillRect(x, 8, 8, 8); }
      else { ctx.strokeStyle = col.light; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, 8.5, 7, 7); }
    }
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the fairness test (DESIGN.md §14)
    _state: function () { return { rays: rays, side: side, speed: speed, lives: lives, R: R }; }
  };
});
