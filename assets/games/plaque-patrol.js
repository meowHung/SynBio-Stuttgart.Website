/* Plaque Patrol — the DentoZym minigame (DESIGN.md §14).
   Mechanic: grid defence against spreading. Plaque appears on the tooth
   surface and grows in three stages; at the third stage it spreads to its
   neighbours. Move the enzyme mix and clear spots before the biofilm covers
   half of the surface.
   Fair by construction (2026-12-04): new spots and growth have a floor of 0.9 s and
   1.2 s, so the spread never outruns a player who moves a few cells per spot. */
SynGame.register("plaque-patrol", function (api) {
  "use strict";

  var COLS = 10, ROWS = 7, CELL = 24;
  var OX = (api.W - COLS * CELL) / 2, OY = 12;
  var cells, cursor, time, spawnIn, growIn;

  function reset() {
    cells = [];
    for (var i = 0; i < COLS * ROWS; i++) cells.push(0);
    cursor = { c: Math.floor(COLS / 2), r: Math.floor(ROWS / 2) };
    time = 0;
    spawnIn = 0.5;
    growIn = 1.2;
  }

  function idx(c, r) { return r * COLS + c; }

  function clean(c, r) {
    var i = idx(c, r);
    if (cells[i] > 0) { api.addScore(cells[i]); cells[i] = 0; }
  }

  function update(dt, input) {
    var slow = api.reduced ? 1.5 : 1;
    time += dt;
    input.events.forEach(function (e) {
      if (e.type === "key") {
        if (e.key === "ArrowLeft") cursor.c = Math.max(0, cursor.c - 1);
        if (e.key === "ArrowRight") cursor.c = Math.min(COLS - 1, cursor.c + 1);
        if (e.key === "ArrowUp") cursor.r = Math.max(0, cursor.r - 1);
        if (e.key === "ArrowDown") cursor.r = Math.min(ROWS - 1, cursor.r + 1);
        if (e.key === " " || e.key === "Enter") clean(cursor.c, cursor.r);
      } else if (e.type === "tap") {
        var c = Math.floor((e.x - OX) / CELL), r = Math.floor((e.y - OY) / CELL);
        if (c >= 0 && c < COLS && r >= 0 && r < ROWS) { cursor = { c: c, r: r }; clean(c, r); }
      }
    });

    spawnIn -= dt;
    if (spawnIn <= 0) {
      var free = [];
      cells.forEach(function (v, i) { if (!v) free.push(i); });
      if (free.length) cells[free[Math.floor(Math.random() * free.length)]] = 1;
      spawnIn = Math.max(0.9, 1.4 - time / 90) * slow;
    }

    growIn -= dt;
    if (growIn <= 0) {
      growIn = Math.max(1.2, 1.8 - time / 80) * slow;
      var next = cells.slice();
      cells.forEach(function (v, i) {
        if (v > 0 && v < 3 && Math.random() < 0.5) next[i] = v + 1;
        if (v === 3 && Math.random() < 0.3) {                 // mature biofilm spreads
          var c = i % COLS, r = Math.floor(i / COLS);
          var n = [[c + 1, r], [c - 1, r], [c, r + 1], [c, r - 1]][Math.floor(Math.random() * 4)];
          if (n[0] >= 0 && n[0] < COLS && n[1] >= 0 && n[1] < ROWS && !next[idx(n[0], n[1])]) next[idx(n[0], n[1])] = 1;
        }
      });
      cells = next;
    }

    var covered = cells.filter(function (v) { return v === 3; }).length;
    if (covered >= cells.length / 2) api.end("The biofilm closed.");
  }

  function draw(ctx) {
    var col = api.colours;
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, api.H);
    // the tooth surface
    ctx.fillStyle = col.light;
    ctx.fillRect(OX - 4, OY - 4, COLS * CELL + 8, ROWS * CELL + 8);
    for (var r = 0; r < ROWS; r++) {
      for (var c = 0; c < COLS; c++) {
        var v = cells[idx(c, r)], x = OX + c * CELL, y = OY + r * CELL;
        if (!v) continue;
        // the stage is shown by size as well as colour: 8, 16, 24 px
        var s = v * 8, o = (CELL - s) / 2;
        ctx.fillStyle = v === 3 ? col.b : col.c;
        ctx.fillRect(x + o, y + o, s, s);
      }
    }
    ctx.strokeStyle = col.a;
    ctx.lineWidth = 2;
    ctx.strokeRect(OX + cursor.c * CELL + 1, OY + cursor.r * CELL + 1, CELL - 2, CELL - 2);

    var covered = cells.filter(function (v) { return v === 3; }).length;
    var y0 = OY + ROWS * CELL + 14, w = COLS * CELL;
    ctx.strokeStyle = col.light;
    ctx.lineWidth = 1;
    ctx.strokeRect(OX + 0.5, y0 + 0.5, w - 1, 7);
    ctx.fillStyle = col.b;
    ctx.fillRect(OX, y0, w * Math.min(1, covered / (cells.length / 2)), 8);
    ctx.font = col.font;
    ctx.textBaseline = "top";
    ctx.fillStyle = col.light;
    ctx.fillText("BIOFILM", OX, y0 + 12);
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the fairness test (DESIGN.md §14)
    _state: function () { return { cells: cells, cursor: cursor, COLS: COLS, ROWS: ROWS }; }
  };
});
