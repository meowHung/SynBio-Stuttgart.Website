/* Coat — the TAGC minigame (DESIGN.md §14).
   Mechanic: flood fill in few moves. The coating starts in the top-left
   corner. Each move gives it a new colour, and it takes over every
   neighbouring patch of that colour. Cover the whole surface within the
   move limit; every covered surface brings the next one.
   Fair by construction (2026-12-04): each surface is solved by a simple strategy
   when it is made, and its move limit is that solution plus three, so it can
   always be covered in time. */
SynGame.register("coat", function (api) {
  "use strict";

  var COLS = 12, ROWS = 8, CELL = 20;
  var OX = (api.W - COLS * CELL) / 2, OY = 8;
  var KINDS = 4, SLACK = 3, MOST = 20;
  var grid, moves, choice, surface, limit;

  function newSurface() {
    var need;
    do {
      grid = [];
      for (var r = 0; r < ROWS; r++) {
        grid.push([]);
        for (var c = 0; c < COLS; c++) grid[r].push(Math.floor(Math.random() * KINDS));
      }
      need = solve(grid);
    } while (need + SLACK > MOST);
    limit = need + SLACK;
    moves = 0;
  }

  // a simple strategy: always take the colour that coats the most cells next
  function solve(start) {
    var g = start.map(function (row) { return row.slice(); }), n = 0;
    while (region(g).length < COLS * ROWS) {
      var best = -1, bestSize = -1, kind = g[0][0];
      for (var k = 0; k < KINDS; k++) {
        if (k === kind) continue;
        var t = g.map(function (row) { return row.slice(); });
        region(t).forEach(function (p) { t[p[0]][p[1]] = k; });
        var size = region(t).length;
        if (size > bestSize) { bestSize = size; best = k; }
      }
      region(g).forEach(function (p) { g[p[0]][p[1]] = best; });
      n += 1;
    }
    return n;
  }

  function reset() { surface = 1; choice = 0; newSurface(); }

  function region(g) {
    g = g || grid;
    var kind = g[0][0], seen = {}, stack = [[0, 0]], out = [];
    while (stack.length) {
      var p = stack.pop(), key = p[0] + "," + p[1];
      if (seen[key] || p[0] < 0 || p[0] >= ROWS || p[1] < 0 || p[1] >= COLS || g[p[0]][p[1]] !== kind) continue;
      seen[key] = true;
      out.push(p);
      stack.push([p[0] + 1, p[1]], [p[0] - 1, p[1]], [p[0], p[1] + 1], [p[0], p[1] - 1]);
    }
    return out;
  }

  function apply(kind) {
    if (kind === grid[0][0]) return;
    region().forEach(function (p) { grid[p[0]][p[1]] = kind; });
    moves += 1;
    if (region().length === COLS * ROWS) {
      api.addScore(10 + (limit - moves) * 2);
      surface += 1;
      newSurface();
    } else if (moves >= limit) {
      api.end("Germs remain on surface " + surface + ".");
    }
  }

  function update(dt, input) {
    input.events.forEach(function (e) {
      if (e.type === "key") {
        if (e.key >= "1" && e.key <= "4") { choice = Number(e.key) - 1; apply(choice); }
        if (e.key === "ArrowLeft") choice = (choice + KINDS - 1) % KINDS;
        if (e.key === "ArrowRight") choice = (choice + 1) % KINDS;
        if (e.key === " " || e.key === "Enter") apply(choice);
      } else if (e.type === "tap") {
        var c = Math.floor((e.x - OX) / CELL), r = Math.floor((e.y - OY) / CELL);
        if (r >= 0 && r < ROWS && c >= 0 && c < COLS) { choice = grid[r][c]; apply(choice); return; }
        var sy = OY + ROWS * CELL + 12;
        if (e.y >= sy && e.y <= sy + 24) {
          var k = Math.floor((e.x - OX) / 32);
          if (k >= 0 && k < KINDS) { choice = k; apply(k); }
        }
      }
    });
  }

  // every colour also has its own mark, so the game never relies on colour alone
  function mark(ctx, kind, x, y, s, ink) {
    ctx.fillStyle = ink;
    var m = s / 2;
    if (kind === 0) ctx.fillRect(x + m - 2, y + m - 2, 4, 4);                       // dot
    if (kind === 1) ctx.fillRect(x + 4, y + m - 1, s - 8, 2);                       // bar
    if (kind === 2) { ctx.fillRect(x + m - 1, y + 4, 2, s - 8); ctx.fillRect(x + 4, y + m - 1, s - 8, 2); } // cross
  }

  function draw(ctx) {
    var col = api.colours, tones = [col.a, col.b, col.c, col.light];
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, api.H);
    var covered = {};
    region().forEach(function (p) { covered[p[0] + "," + p[1]] = true; });
    for (var r = 0; r < ROWS; r++) {
      for (var c = 0; c < COLS; c++) {
        var x = OX + c * CELL, y = OY + r * CELL, k = grid[r][c];
        ctx.fillStyle = tones[k];
        ctx.fillRect(x, y, CELL, CELL);
        mark(ctx, k, x, y, CELL, col.ground);
      }
    }
    // outline of the coated area's corner
    ctx.strokeStyle = col.light;
    ctx.lineWidth = 2;
    ctx.strokeRect(OX - 3, OY - 3, CELL + 6, CELL + 6);

    var sy = OY + ROWS * CELL + 12;
    ctx.font = col.font;
    ctx.textBaseline = "top";
    for (var i = 0; i < KINDS; i++) {
      var sx = OX + i * 32;
      ctx.fillStyle = tones[i];
      ctx.fillRect(sx, sy, 24, 24);
      mark(ctx, i, sx, sy, 24, col.ground);
      if (i === choice) { ctx.strokeStyle = col.light; ctx.strokeRect(sx - 3, sy - 3, 30, 30); }
      ctx.fillStyle = col.light;
      ctx.fillText(String(i + 1), sx + 9, sy + 28);
    }
    var right = OX + COLS * CELL, m = "MOVES " + moves + "/" + limit, f = "SURFACE " + surface;
    ctx.fillText(m, right - ctx.measureText(m).width, sy + 2);
    ctx.fillText(f, right - ctx.measureText(f).width, sy + 16);
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the fairness test (DESIGN.md §14)
    _state: function () { return { grid: grid, limit: limit, moves: moves, surface: surface }; }
  };
});
