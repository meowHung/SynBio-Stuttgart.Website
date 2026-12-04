/* Unclog — the Light up the Pipe minigame (DESIGN.md §14).
   Mechanic: rotating pipe tiles. Turn the pieces until the enzymes can flow
   from the inlet (left) to the outlet (right) before the fat plug closes the
   drain. Every level is solvable: a path is laid first, then every piece is
   turned at random.
   Fair by construction (2026-12-04): the time for a level is worked out from the
   turns and moves its path needs (about a second per turn), more generous on the
   first levels; it used to shrink to 9 s however long the path was. */
SynGame.register("unclog", function (api) {
  "use strict";

  var COLS = 6, ROWS = 5, CELL = 36;
  var OX = (api.W - COLS * CELL) / 2, OY = 12;
  var BAR_Y = OY + ROWS * CELL + 14;
  var N = 1, E = 2, S = 4, W = 8;
  var DIRS = [[N, -1, 0, S], [E, 0, 1, W], [S, 1, 0, N], [W, 0, -1, E]];  // bit, dr, dc, opposite

  var grid, inRow, outRow, cursor, level, timeLeft, timeTotal, solved, flowT, reached;

  function rotate(m) { return ((m << 1) | (m >> 3)) & 15; }

  function randomPiece() {
    return Math.random() < 0.5 ? (Math.random() < 0.5 ? N | S : E | W)
                               : [N | E, E | S, S | W, W | N][Math.floor(Math.random() * 4)];
  }

  function layPath() {
    // a walk from the inlet to the last column without revisiting a cell
    var path = [[inRow, 0]], seen = {}, r = inRow, c = 0;
    seen[r + "," + c] = true;
    while (c < COLS - 1) {
      var options = [[r, c + 1]];
      if (Math.random() < 0.55) {
        [[r - 1, c], [r + 1, c]].forEach(function (p) {
          if (p[0] >= 0 && p[0] < ROWS && !seen[p[0] + "," + p[1]]) options.push(p, p);
        });
      }
      var next = options[Math.floor(Math.random() * options.length)];
      r = next[0]; c = next[1];
      seen[r + "," + c] = true;
      path.push([r, c]);
    }
    while (r !== outRow) {
      r += outRow > r ? 1 : -1;
      if (seen[r + "," + c]) break;
      seen[r + "," + c] = true;
      path.push([r, c]);
    }
    outRow = r;   // if the walk had to stop early, the outlet moves to where it ended
    return path;
  }

  function newLevel() {
    inRow = Math.floor(Math.random() * ROWS);
    outRow = Math.floor(Math.random() * ROWS);
    grid = [];
    for (var r = 0; r < ROWS; r++) {
      grid.push([]);
      for (var c = 0; c < COLS; c++) grid[r].push(randomPiece());
    }
    var path = layPath(), solution = [];
    path.forEach(function (cell, i) {
      var m = 0;
      var prev = i === 0 ? [cell[0], -1] : path[i - 1];
      var next = i === path.length - 1 ? [cell[0], COLS] : path[i + 1];
      [prev, next].forEach(function (o) {
        DIRS.forEach(function (d) {
          if (cell[0] + d[1] === o[0] && cell[1] + d[2] === o[1]) m |= d[0];
        });
      });
      grid[cell[0]][cell[1]] = m;
      solution.push(m);
    });
    for (r = 0; r < ROWS; r++) {
      for (c = 0; c < COLS; c++) {
        var turns = Math.floor(Math.random() * 4);
        for (var t = 0; t < turns; t++) grid[r][c] = rotate(grid[r][c]);
      }
    }
    if (check()) grid[path[0][0]][path[0][1]] = rotate(grid[path[0][0]][path[0][1]]);
    // turns the path needs, at the least: a straight piece is right after 0 or 1 turn
    var turnsNeeded = 0;
    path.forEach(function (cell, i) {
      var m = grid[cell[0]][cell[1]], k = 0;
      while (m !== solution[i] && k < 4) { m = rotate(m); k += 1; }
      turnsNeeded += k;
    });
    var ease = Math.max(1, 1.8 - 0.1 * (level - 1));
    timeTotal = (5 + 1.0 * turnsNeeded + 0.45 * path.length) * ease * (api.reduced ? 1.5 : 1);
    timeLeft = timeTotal;
    solved = false;
    flowT = 0;
    cursor = { r: inRow, c: 0 };
    check();
  }

  // flood from the inlet; true when the flow leaves through the outlet
  function check() {
    reached = {};
    if (!(grid[inRow][0] & W)) return false;
    var queue = [[inRow, 0]], out = false;
    reached[inRow + ",0"] = true;
    while (queue.length) {
      var cell = queue.shift(), m = grid[cell[0]][cell[1]];
      DIRS.forEach(function (d) {
        if (!(m & d[0])) return;
        var r = cell[0] + d[1], c = cell[1] + d[2];
        if (c === COLS && r === outRow && d[0] === E) { out = true; return; }
        if (r < 0 || r >= ROWS || c < 0 || c >= COLS) return;
        if (!(grid[r][c] & d[3]) || reached[r + "," + c]) return;
        reached[r + "," + c] = true;
        queue.push([r, c]);
      });
    }
    return out;
  }

  function reset() { level = 1; newLevel(); }

  function turn(r, c) {
    grid[r][c] = rotate(grid[r][c]);
    if (check()) { solved = true; flowT = api.reduced ? 0 : 0.8; }
  }

  function update(dt, input) {
    if (solved) {
      flowT -= dt;
      if (flowT <= 0) {
        api.addScore(10 + Math.ceil(timeLeft));
        level += 1;
        newLevel();
      }
      return;
    }
    input.events.forEach(function (e) {
      if (e.type === "key") {
        if (e.key === "ArrowUp") cursor.r = Math.max(0, cursor.r - 1);
        if (e.key === "ArrowDown") cursor.r = Math.min(ROWS - 1, cursor.r + 1);
        if (e.key === "ArrowLeft") cursor.c = Math.max(0, cursor.c - 1);
        if (e.key === "ArrowRight") cursor.c = Math.min(COLS - 1, cursor.c + 1);
        if (e.key === " " || e.key === "Enter") turn(cursor.r, cursor.c);
      } else if (e.type === "tap") {
        var c = Math.floor((e.x - OX) / CELL), r = Math.floor((e.y - OY) / CELL);
        if (r >= 0 && r < ROWS && c >= 0 && c < COLS) { cursor = { r: r, c: c }; turn(r, c); }
      }
    });
    if (solved) return;
    timeLeft -= dt;
    if (timeLeft <= 0) api.end("The drain clogged at level " + level + ".");
  }

  function drawPiece(ctx, x, y, m, colour, clamp) {
    var mid = CELL / 2, band = 12, h = band / 2;
    ctx.fillStyle = colour;
    ctx.fillRect(x + mid - h, y + mid - h, band, band);
    if (m & N) ctx.fillRect(x + mid - h, y, band, mid);
    if (m & S) ctx.fillRect(x + mid - h, y + mid, band, mid);
    if (m & W) ctx.fillRect(x, y + mid - h, mid, band);
    if (m & E) ctx.fillRect(x + mid, y + mid - h, mid, band);
    // clamps, like on the Light up the Pipe logo
    ctx.fillStyle = clamp;
    if (m & N) ctx.fillRect(x + mid - h - 2, y + 4, band + 4, 4);
    if (m & S) ctx.fillRect(x + mid - h - 2, y + CELL - 8, band + 4, 4);
    if (m & W) ctx.fillRect(x + 4, y + mid - h - 2, 4, band + 4);
    if (m & E) ctx.fillRect(x + CELL - 8, y + mid - h - 2, 4, band + 4);
  }

  function draw(ctx) {
    var col = api.colours;
    ctx.fillStyle = col.ground;
    ctx.fillRect(0, 0, api.W, api.H);

    // inlet and outlet stubs
    ctx.fillStyle = col.light;
    ctx.fillRect(0, OY + inRow * CELL + CELL / 2 - 6, OX, 12);
    ctx.fillStyle = solved ? col.light : col.b;
    ctx.fillRect(OX + COLS * CELL, OY + outRow * CELL + CELL / 2 - 6, OX, 12);

    for (var r = 0; r < ROWS; r++) {
      for (var c = 0; c < COLS; c++) {
        var x = OX + c * CELL, y = OY + r * CELL;
        var flowing = reached[r + "," + c];
        drawPiece(ctx, x, y, grid[r][c], flowing ? col.light : col.b, col.a);
      }
    }

    // cursor
    ctx.strokeStyle = col.a;
    ctx.lineWidth = 2;
    ctx.strokeRect(OX + cursor.c * CELL + 1, OY + cursor.r * CELL + 1, CELL - 2, CELL - 2);

    // the fat plug grows from the right as time runs out
    var barW = COLS * CELL;
    ctx.strokeStyle = col.light;
    ctx.lineWidth = 1;
    ctx.strokeRect(OX + 0.5, BAR_Y + 0.5, barW - 1, 7);
    ctx.fillStyle = col.a;
    ctx.fillRect(OX + barW * (timeLeft / timeTotal), BAR_Y, barW * (1 - timeLeft / timeTotal), 8);

    ctx.font = col.font;
    ctx.textBaseline = "top";
    ctx.fillStyle = col.light;
    ctx.fillText("LEVEL " + level, OX, BAR_Y + 12);
    ctx.fillText(solved ? "FLOWING" : "FAT PLUG", OX + barW - 48, BAR_Y + 12);
  }

  return {
    reset: reset, update: update, draw: draw,
    // read-only hook for the solvability test (DESIGN.md §14)
    _state: function () { return { grid: grid, inRow: inRow, outRow: outRow, cols: COLS, rows: ROWS, time: timeTotal }; }
  };
});
