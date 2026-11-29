/*
 * Exact punto-banco expected value for a known ten-value composition.
 *
 * This is a direct port of the Python scalar DP. It is intentionally small and
 * dependency-free so it can be embedded in a single HTML file. The page
 * validates it against 200 Python-generated fixtures at load time.
 */
(function (root) {
  "use strict";

  var PAY = (function () {
    var t = [];
    for (var pt = 0; pt < 10; pt++) {
      var row = [];
      for (var bt = 0; bt < 10; bt++) {
        var banker = bt > pt ? 0.95 : bt < pt ? -1.0 : 0.0;
        var player = pt > bt ? 1.0 : pt < bt ? -1.0 : 0.0;
        var tie = pt === bt ? 8.0 : -1.0;
        row.push([banker, player, tie]);
      }
      t.push(row);
    }
    return t;
  })();

  // Rows are Banker two-card totals 0..7; columns are the Player third card.
  var TABLEAU = [
    [true, true, true, true, true, true, true, true, true, true],
    [true, true, true, true, true, true, true, true, true, true],
    [true, true, true, true, true, true, true, true, true, true],
    [true, true, true, true, true, true, true, true, false, true],
    [false, false, true, true, true, true, true, true, false, false],
    [false, false, false, false, true, true, true, true, false, false],
    [false, false, false, false, false, false, true, true, false, false],
    [false, false, false, false, false, false, false, false, false, false]
  ];

  function sum(a) {
    var s = 0;
    for (var i = 0; i < 10; i++) s += a[i];
    return s;
  }

  function computeEV(counts) {
    var C = counts.slice();
    var N = sum(C);
    if (N < 6) throw new Error("at least six cards are needed");
    var acc = [0.0, 0.0, 0.0];
    var dealWeight = 0.0;
    var inv1 = 1.0 / (N * (N - 1));
    var inv2 = 1.0 / ((N - 2) * (N - 3));

    function add(w, p) {
      acc[0] += w * p[0];
      acc[1] += w * p[1];
      acc[2] += w * p[2];
      dealWeight += w;
    }

    for (var a = 0; a < 10; a++) {
      if (C[a] === 0) continue;
      for (var b = a; b < 10; b++) {
        var waysP = a === b ? C[a] * (C[a] - 1) : 2 * C[a] * C[b];
        if (!waysP) continue;
        var wp = waysP * inv1;
        var C2 = C.slice();
        C2[a] -= 1;
        C2[b] -= 1;
        var pt = (a + b) % 10;
        for (var c = 0; c < 10; c++) {
          if (C2[c] === 0) continue;
          for (var d = c; d < 10; d++) {
            var waysB = c === d ? C2[c] * (C2[c] - 1) : 2 * C2[c] * C2[d];
            if (!waysB) continue;
            var wb = waysB * inv2;
            var C4 = C2.slice();
            C4[c] -= 1;
            C4[d] -= 1;
            var bt = (c + d) % 10;
            var w = wp * wb;
            var r, s, cr, cs, pr, ps, p, ww, pt3, N4, N5;

            if (pt >= 8 || bt >= 8) {
              add(w, PAY[pt][bt]);
              continue;
            }
            if (pt <= 5) {
              N4 = N - 4;
              for (r = 0; r < 10; r++) {
                cr = C4[r];
                if (!cr) continue;
                pr = cr / N4;
                pt3 = (pt + r) % 10;
                C4[r] -= 1;
                if (TABLEAU[bt][r]) {
                  N5 = N4 - 1;
                  for (s = 0; s < 10; s++) {
                    cs = C4[s];
                    if (!cs) continue;
                    ps = cs / N5;
                    p = PAY[pt3][(bt + s) % 10];
                    ww = w * pr * ps;
                    add(ww, p);
                  }
                } else {
                  p = PAY[pt3][bt];
                  ww = w * pr;
                  add(ww, p);
                }
                C4[r] += 1;
              }
            } else {
              if (bt <= 5) {
                N4 = N - 4;
                for (s = 0; s < 10; s++) {
                  cs = C4[s];
                  if (!cs) continue;
                  p = PAY[pt][(bt + s) % 10];
                  ww = w * (cs / N4);
                  add(ww, p);
                }
              } else {
                add(w, PAY[pt][bt]);
              }
            }
          }
        }
      }
    }
    if (Math.abs(dealWeight - 1.0) > 1e-9) {
      throw new Error("deal weights sum to " + dealWeight + ", not 1");
    }
    return acc;
  }

  function kellyForSide(ev, bankroll, half) {
    var eb = ev[0], ep = ev[1], et = ev[2];
    var best = Math.max(eb, ep);
    if (best <= 1e-12) return { side: null, stake: 0.0, f: 0.0 };
    var pB = -(eb + ep) / 0.05;
    var pP = ep + pB;
    var pT = (1.0 + et) / 9.0;
    var side, P, L, b;
    if (eb >= ep) {
      side = "banker";
      P = pB;
      L = pP;
      b = 0.95;
    } else {
      side = "player";
      P = pP;
      L = pB;
      b = 1.0;
    }
    var denom = b * (P + L);
    var f = denom > 0 ? (P * b - L) / denom : 0.0;
    var stake = Math.min(100.0, Math.max(1.0, (half || 0.5) * f * (bankroll || 1000.0)));
    return { side: side, stake: stake, f: f, P: P, L: L, b: b, pT: pT };
  }

  var engine = { computeEV: computeEV, kellyForSide: kellyForSide, PAY: PAY, TABLEAU: TABLEAU };
  if (typeof module !== "undefined" && module.exports) module.exports = engine;
  root.BaccaratEngine = engine;
})(typeof globalThis !== "undefined" ? globalThis : this);
