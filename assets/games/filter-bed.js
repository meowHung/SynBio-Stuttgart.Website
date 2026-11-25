/* Filter Bed — the LAC-MAN minigame (DESIGN.md §14).
   Mechanic: catching. Drops fall into the treatment plant. Catch the
   pharmaceutical molecules with the silica-foam bar and let clean water pass.
   A molecule that gets through, or a water drop held back, costs a life. */
SynGame.register("filter-bed", function (api) {
  "use strict";

  var BAR_W = 56, BAR_H = 8, BAR_Y = api.H - 32, STEP_X = 16;
  var LABELS = { d: "D", c: "C" };            // diclofenac, carbamazepine
  var bar, items, speed, spawnIn, lives, time;

  function reset() {
    bar = (api.W - BAR_W) / 2;
    items = [];
    speed = api.reduced ? 36 : 52;
    spawnIn = 0.6;
    lives = 3;
    time = 0;
  }

  function spawn() {
    var r = Math.random();
    var kind = r < 0.35 ? "water" : (r < 0.7 ? "d" : "c");
    items.push({ kind: kind, x: 16 + Math.floor(Math.random() * ((api.W - 48) / 8)) * 8, y: -16 });
    spawnIn = Math.max(0.4, 1.1 - time / 60) * (0.8 + Math.random() * 0.4);
  }

  function update(dt, input) {
    time += dt;
    speed += dt * (api.reduced ? 0.5 : 1);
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
      if (it.y > api.H) {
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
    // the silica-foam bar
    ctx.fillStyle = col.light;
    ctx.fillRect(Math.round(bar), BAR_Y, BAR_W, BAR_H);
    for (var i = 4; i < BAR_W; i += 8) { ctx.fillStyle = col.ground; ctx.fillRect(Math.round(bar) + i, BAR_Y + 2, 2, 2); }

    ctx.fillStyle = col.light;
    ctx.fillText("CATCH D AND C, LET WATER PASS", 8, api.H - 16);
    for (var j = 0; j < 3; j++) {
      var lx = api.W - 16 - j * 12;
      if (j < lives) { ctx.fillStyle = col.light; ctx.fillRect(lx, 8, 8, 8); }
      else { ctx.strokeStyle = col.light; ctx.lineWidth = 1; ctx.strokeRect(lx + 0.5, 8.5, 7, 7); }
    }
  }

  return { reset: reset, update: update, draw: draw };
});
