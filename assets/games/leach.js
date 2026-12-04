/* Leach — the ARALEX minigame (DESIGN.md §14).
   Mechanic: clearing connected clusters on a grid. Each acid drop dissolves a
   connected cluster (two or more tiles) of one metal; the tiles above fall
   down and empty columns close up. Bigger clusters recover more metal. When no
   cluster is left, the next board starts (a cleared board earns a bonus and more
   acid); the round ends only when the acid runs out (2026-12-04: it used to end on
   the first board with single tiles left). */
SynGame.register("leach", function (api) {
  "use strict";

  var COLS = 10, ROWS = 7, CELL = 24;
  var OX = (api.W - COLS * CELL) / 2, OY = 12;
  var METALS = ["PT", "RH", "PD"];          // platinum, rhodium, palladium
  var DROPS = 14, MORE = 6, SHOWN = 12;       // acid at the start, per new board, drawn as cells

  var grid, cursor, drops, board;

  function fill() {
    do {                                                    // a new board always has a cluster
      grid = [];
      for (var c = 0; c < COLS; c++) {
        grid.push([]);
        for (var r = 0; r < ROWS; r++) grid[c].push(Math.floor(Math.random() * METALS.length));
      }
    } while (!anyMove());
  }

  function reset() { fill(); cursor = { c: 0, r: ROWS - 1 }; drops = DROPS; board = 1; }

  // grid[c][r], r = 0 is the bottom row; a column shrinks when tiles dissolve
  function at(c, r) { return grid[c] && grid[c][r] !== undefined ? grid[c][r] : -1; }

  function cluster(c, r) {
    var kind = at(c, r);
    if (kind < 0) return [];
    var seen = {}, stack = [[c, r]], out = [];
    while (stack.length) {
      var p = stack.pop(), key = p[0] + "," + p[1];
      if (seen[key] || at(p[0], p[1]) !== kind) continue;
      seen[key] = true;
      out.push(p);
      stack.push([p[0] + 1, p[1]], [p[0] - 1, p[1]], [p[0], p[1] + 1], [p[0], p[1] - 1]);
    }
    return out;
  }

  function anyMove() {
    for (var c = 0; c < grid.length; c++)
      for (var r = 0; r < grid[c].length; r++)
        if (cluster(c, r).length > 1) return true;
    return false;
  }

  function dissolve(c, r) {
    var group = cluster(c, r);
    if (group.length < 2) return;
    drops -= 1;
    api.addScore(group.length * (group.length - 1));
    group.sort(function (a, b) { return b[1] - a[1]; });      // remove from the top down
    group.forEach(function (p) { grid[p[0]].splice(p[1], 1); });
    grid = grid.filter(function (col) { return col.length; });
    if (drops <= 0) { api.end("Out of acid."); return; }
    if (!grid.length || !anyMove()) {                         // board done: the next one
      if (!grid.length) { api.addScore(50); drops += MORE; }  // cleared completely: bonus and acid
      else drops += Math.max(0, MORE - leftover());            // fewer tiles left, more acid
      board += 1;
      fill();
    }
    cursor.c = Math.min(cursor.c, grid.length - 1);
    cursor.r = Math.min(cursor.r, ROWS - 1);
  }

  function leftover() {
    return grid.reduce(function (n, col) { return n + col.length; }, 0);
  }

  function update(dt, input) {
    input.events.forEach(function (e) {
      if (e.type === "key") {
        if (e.key === "ArrowLeft") cursor.c = Math.max(0, cursor.c - 1);
        if (e.key === "ArrowRight") cursor.c = Math.min(grid.length - 1, cursor.c + 1);
        if (e.key === "ArrowUp") cursor.r = Math.min(ROWS - 1, cursor.r + 1);
        if (e.key === "ArrowDown") cursor.r = Math.max(0, cursor.r - 1);
        if (e.key === " " || e.key === "Enter") dissolve(cursor.c, cursor.r);
      } else if (e.type === "tap") {
        var c = Math.floor((e.x - OX) / CELL), r = ROWS - 1 - Math.floor((e.y - OY) / CELL);
        if (c >= 0 && c < grid.length && r >= 0 && r < ROWS) { cursor = { c: c, r: r }; dissolve(c, r); }
      }
    });
  }

  function draw(ctx) {
    var col = api.colours, tones = [col.a, col.b, col.c];
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, api.H);
    ctx.font = col.font;
    ctx.textBaseline = "top";
    var hint = cluster(cursor.c, cursor.r);
    var hot = {};
    if (hint.length > 1) hint.forEach(function (p) { hot[p[0] + "," + p[1]] = true; });
    for (var c = 0; c < grid.length; c++) {
      for (var r = 0; r < grid[c].length; r++) {
        var x = OX + c * CELL, y = OY + (ROWS - 1 - r) * CELL, k = grid[c][r];
        ctx.fillStyle = tones[k];
        ctx.fillRect(x + 1, y + 1, CELL - 2, CELL - 2);
        ctx.fillStyle = hot[c + "," + r] ? col.light : col.ground;   // the label names the metal: never colour alone
        ctx.fillText(METALS[k], x + 5, y + 7);
      }
    }
    ctx.strokeStyle = col.light;
    ctx.lineWidth = 2;
    ctx.strokeRect(OX + cursor.c * CELL + 1, OY + (ROWS - 1 - cursor.r) * CELL + 1, CELL - 2, CELL - 2);

    var y0 = OY + ROWS * CELL + 12;
    ctx.fillStyle = col.light;
    ctx.fillText("ACID", OX, y0 + 1);
    for (var i = 0; i < Math.min(drops, SHOWN); i++) ctx.fillRect(OX + 40 + i * 8, y0, 6, 10);
    if (drops > SHOWN) ctx.fillText("+" + (drops - SHOWN), OX + 40 + SHOWN * 8 + 2, y0 + 1);
    var label = "BOARD " + board;
    ctx.fillText(label, OX + COLS * CELL - ctx.measureText(label).width, y0 + 1);
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the fairness test (DESIGN.md §14)
    _state: function () { return { grid: grid, drops: drops, board: board }; }
  };
});
