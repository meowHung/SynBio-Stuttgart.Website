/* Filter Bed — the LAC-MAN minigame (DESIGN.md §14).
   Mechanic: catching. Drops fall into the treatment plant. Catch the
   pharmaceutical molecules with the silica-foam bar and let clean water pass.
   A molecule that gets through, or a water drop held back, costs a life.
   Fair by construction (2026-12-04): every drop lands where the bar can get to
   in time from the one before, water never lands right beside a molecule that
   arrives with it, and the speed has a ceiling. */
SynGame.register("filter-bed", function (api) {
  "use strict";

  var BAR_W = 56, BAR_H = 8, BAR_Y = api.H - 40, STEP_X = 16;
  var TOP = 24, FOOT = BAR_Y + BAR_H + 8;     // drops appear below the lives and vanish above the text
  var LABELS = { d: "D", c: "C" };            // diclofenac, carbamazepine
  var REACH = 130;                            // px per second the bar can surely cover (keys held), with time to dodge
  var APART = BAR_W + 16;                     // water this far from a molecule can be avoided
  var MAX_SPEED = api.reduced ? 80 : 110;
  var bar, items, speed, spawnIn, lives, time, last, lastMol;

  function reset() {
    bar = (api.W - BAR_W) / 2;
    items = [];
    speed = api.reduced ? 36 : 52;
    spawnIn = 0.6;
    lives = 3;
    time = 0;
    last = null;
    lastMol = null;
  }

  function spawn() {
    var r = Math.random();
    var kind = r < 0.35 ? "water" : (r < 0.7 ? "d" : "c");
    var lo = 16, hi = api.W - 32, x, gap = 0, mixed = false;
    if (last) {
      gap = time - last.t;                               // drops fall together: the same gap at the bar
      mixed = (kind === "water") !== (last.kind === "water");
    }
    if (kind !== "water" && lastMol) {                   // the bar waits where the last molecule was caught
      var reach = REACH * (time - lastMol.t);
      lo = Math.max(lo, lastMol.x - reach);
      hi = Math.min(hi, lastMol.x + reach);
    }
    var spots = [];                                      // on the 8px grid, inside the reach
    for (var o = Math.ceil(lo / 8) * 8; o <= hi; o += 8) spots.push(o);
    if (!spots.length) spots.push(lastMol ? lastMol.x : 16);
    if (kind === "water" && lastMol && time - lastMol.t < 1.2) {   // not onto the bar that waits there
      var dry = spots.filter(function (o) { return Math.abs(o - lastMol.x) >= APART; });
      if (dry.length) spots = dry;
    }
    if (last && mixed && gap < 0.8) {                    // water and a molecule close in time: far apart
      var apart = spots.filter(function (o) { return Math.abs(o - last.x) >= APART; });
      if (apart.length) spots = apart;
      else kind = last.kind === "water" ? "water" : (Math.random() < 0.5 ? "d" : "c");
    }
    x = spots[Math.floor(Math.random() * spots.length)];
    items.push({ kind: kind, x: x, y: TOP - 16 });
    last = { kind: kind, x: x, t: time };
    if (kind !== "water") lastMol = last;
    spawnIn = Math.max(0.45, Math.max(0.45, 1.1 - time / 60) * (0.8 + Math.random() * 0.4));
  }

  function update(dt, input) {
    time += dt;
    speed = Math.min(MAX_SPEED, speed + dt * (api.reduced ? 0.5 : 1));
    input.events.forEach(function (e) {
      if (e.type === "key" && e.key === "ArrowLeft") bar -= STEP_X;
      if (e.type === "key" && e.key === "ArrowRight") bar += STEP_X;
      if (e.type === "swipe" && e.dir === "left") bar -= STEP_X * 3;
      if (e.type === "swipe" && e.dir === "right") bar += STEP_X * 3;
      if (e.type === "tap") bar = e.x - BAR_W / 2;
    });
    bar = Math.max(0, Math.min(api.W - BAR_W, bar));

    spawnIn -= dt;
    if (spawnIn <= 0) spawn();
    items.forEach(function (it) { it.y += speed * dt; });
    items = items.filter(function (it) {
      var caught = it.y + 16 >= BAR_Y && it.y <= BAR_Y + BAR_H && it.x + 16 > bar && it.x < bar + BAR_W;
      if (caught) {
        if (it.kind === "water") lives -= 1; else api.addScore(1);
        return false;
      }
      if (it.y > FOOT) {
        if (it.kind !== "water") lives -= 1;
        return false;
      }
      return true;
    });
    if (lives <= 0) api.end("Residues reached the river.");
  }

  function draw(ctx) {
    var col = api.colours;
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, api.H);
    ctx.font = col.font;
    ctx.textBaseline = "top";
    items.forEach(function (it) {
      var x = Math.round(it.x), y = Math.round(it.y);
      if (it.kind === "water") {                 // a drop: narrow top, wide bottom
        ctx.fillStyle = col.c;
        ctx.fillRect(x + 6, y, 4, 4);
        ctx.fillRect(x + 4, y + 4, 8, 4);
        ctx.fillRect(x + 2, y + 8, 12, 8);
      } else {                                   // a molecule: a ring with its letter
        ctx.fillStyle = it.kind === "d" ? col.a : col.b;
        ctx.fillRect(x, y, 16, 16);
        ctx.fillStyle = col.ground;
        ctx.fillText(LABELS[it.kind], x + 5, y + 3);
      }
    });
    // the top and the foot of the plant: drops come out of the top and leave through the foot
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, TOP);
    ctx.fillRect(0, FOOT, api.W, api.H - FOOT);
    ctx.fillStyle = col.c;
    ctx.fillRect(0, TOP - 2, api.W, 2);
    // the silica-foam bar
    ctx.fillStyle = col.light;
    ctx.fillRect(Math.round(bar), BAR_Y, BAR_W, BAR_H);
    for (var i = 4; i < BAR_W; i += 8) { ctx.fillStyle = col.ground; ctx.fillRect(Math.round(bar) + i, BAR_Y + 2, 2, 2); }

    ctx.fillStyle = col.light;
    ctx.fillText("CATCH D AND C, LET WATER PASS", 8, api.H - 18);
    for (var j = 0; j < 3; j++) {
      var lx = api.W - 16 - j * 12;
      if (j < lives) { ctx.fillStyle = col.light; ctx.fillRect(lx, 8, 8, 8); }
      else { ctx.strokeStyle = col.light; ctx.lineWidth = 1; ctx.strokeRect(lx + 0.5, 8.5, 7, 7); }
    }
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the fairness test (DESIGN.md §14)
    _state: function () { return { items: items, bar: bar, lives: lives, BAR_W: BAR_W, BAR_Y: BAR_Y }; }
  };
});
