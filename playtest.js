#!/usr/bin/env node
/* Chess Auto Battle — Node playtest for the HTML/JS engine.
 *
 * Loads the <script> block out of index.html (the same code the
 * browser runs), then:
 *   1. Cross-checks scripted lines against the Python engine
 *      (identical SAN history, status and final board).
 *   2. Plays full AI-vs-AI games to completion and asserts each one
 *      ends legally (checkmate / stalemate / draw) with every move
 *      verified legal by replaying from scratch.
 *
 * Run:  node playtest.js
 */

'use strict';
var fs = require('fs');
var path = require('path');

var html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
var match = html.match(/<script>([\s\S]*?)<\/script>/);
if (!match) { console.error('FAIL: no <script> block found in index.html'); process.exit(1); }

var moduleStub = { exports: {} };
var factory = new Function('module', 'exports', match[1]);
factory(moduleStub, moduleStub.exports);
var Chess = moduleStub.exports;

var failures = 0;
function check(name, cond, extra) {
  if (cond) { console.log('  ok  ' + name); }
  else { failures++; console.log('  FAIL  ' + name + (extra ? ' — ' + extra : '')); }
}

function boardString(g) {
  var rows = [];
  for (var r = 0; r < 8; r++) {
    var row = '';
    for (var c = 0; c < 8; c++) row += g.board[r * 8 + c] || '.';
    rows.push(row);
  }
  return rows.join('/');
}

/* ---------- 1. Cross-checks against the Python engine ---------- */
console.log('Cross-checks (JS engine vs Python engine):');

function checkLine(label, setup, ucis, expectedSan, expectedState, expectedWinner, expectedBoard) {
  var g = setup();
  var sans = [];
  try {
    ucis.forEach(function (u) { sans.push(Chess.makeUCI(g, u)); });
  } catch (e) {
    check(label + ' plays without error', false, e.message);
    return;
  }
  check(label + ' SAN', sans.join(' ') === expectedSan,
    'got "' + sans.join(' ') + '", want "' + expectedSan + '"');
  var st = Chess.gameStatus(g);
  check(label + ' status', st.state === expectedState && st.winner === expectedWinner,
    'got ' + JSON.stringify(st) + ', want ' + expectedState + '/' + expectedWinner);
  check(label + ' board', boardString(g) === expectedBoard,
    'got ' + boardString(g));
}

checkLine("fool's mate", function () { return Chess.newGame(); },
  ['f2f3', 'e7e5', 'g2g4', 'd8h4'],
  'f3 e5 g4 Qh4#', 'checkmate', 'b',
  'rnb.kbnr/pppp.ppp/......../....p.../......Pq/.....P../PPPPP..P/RNBQKBNR');
checkLine("scholar's mate", function () { return Chess.newGame(); },
  ['e2e4', 'e7e5', 'f1c4', 'b8c6', 'd1h5', 'g8f6', 'h5f7'],
  'e4 e5 Bc4 Nc6 Qh5 Nf6 Qxf7#', 'checkmate', 'w',
  'r.bqkb.r/pppp.Qpp/..n..n../....p.../..B.P.../......../PPPP.PPP/RNB.K.NR');
checkLine('castling kingside both sides', function () { return Chess.newGame(); },
  ['e2e4', 'e7e5', 'g1f3', 'g8f6', 'f1c4', 'f8c5', 'e1g1', 'e8g8'],
  'e4 e5 Nf3 Nf6 Bc4 Bc5 O-O O-O', 'playing', null,
  'rnbq.rk./pppp.ppp/.....n../..b.p.../..B.P.../.....N../PPPP.PPP/RNBQ.RK.');
checkLine('castling queenside both sides', function () { return Chess.newGame(); },
  ['d2d4', 'd7d5', 'c1f4', 'b8c6', 'b1c3', 'c8f5', 'd1d2', 'd8d7', 'e1c1', 'e8c8'],
  'd4 d5 Bf4 Nc6 Nc3 Bf5 Qd2 Qd7 O-O-O O-O-O', 'playing', null,
  '..kr.bnr/pppqpppp/..n...../...p.b../...P.B../..N...../PPPQPPPP/..KR.BNR');
checkLine('en passant', function () {
  return Chess.gameFromBoard(
    ['........', '........', '........', '...pP...',
     '........', '........', '........', 'K......k'], 'w', null, 'd6');
}, ['e5d6'], 'exd6', 'playing', null,
  '......../......../...P..../......../......../......../......../K......k');
checkLine('promotion', function () {
  return Chess.gameFromBoard(
    ['........', '....P...', '........', '........',
     '........', '........', '........', 'K......k']);
}, ['e7e8q'], 'e8=Q', 'playing', null,
  '....Q.../......../......../......../......../......../......../K......k');
checkLine('stalemate', function () {
  return Chess.gameFromBoard(
    ['.......k', '.....K..', '......Q.', '........',
     '........', '........', '........', '........'], 'b');
}, [], '', 'stalemate', null,
  '.......k/.....K../......Q./......../......../......../......../........');

/* ---------- 2. Basic move-count sanity ---------- */
console.log('Move generation sanity:');
var start = Chess.newGame();
Chess.recordPosition(start);
check('20 legal moves from the start', Chess.legalMoves(start).length === 20);
Chess.makeUCI(start, 'e2e4');
check('20 legal replies after 1.e4', Chess.legalMoves(start).length === 20);
var illegalRejected = false;
try { Chess.makeUCI(start, 'e4e5'); } catch (e) { illegalRejected = true; }
check('illegal move rejected', illegalRejected);

/* ---------- 2b. Input and repetition edge cases ---------- */
console.log('Input validation and repetition identity:');
var badUciRejected = false;
try { Chess.makeUCI(Chess.newGame(), 'a0e4'); } catch (e) { badUciRejected = true; }
check('malformed UCI rejected', badUciRejected);
var depthRejected = false;
try { Chess.bestMove(Chess.newGame(), 0); } catch (e) { depthRejected = true; }
check('invalid search depth rejected', depthRejected);
var noEpCapture = Chess.gameFromBoard([
  'rnbqkbnr','pppppppp','........','........',
  '........','........','PPPPPPPP','RNBQKBNR'
], 'w', null, 'd6');
check('irrelevant en-passant target omitted from repetition key',
  Chess.positionKey(noEpCapture).endsWith(' -'));
var pinnedEp = Chess.gameFromBoard([
  '....r..k','........','........','...pP...',
  '........','........','........','....K...'
], 'w', null, 'd6');
check('illegal pinned en-passant target omitted from repetition key',
  Chess.positionKey(pinnedEp).endsWith(' -'));

/* ---------- 3. Full AI games ---------- */
console.log('Full AI games (depth 2, seeds 11/22/33):');
[11, 22, 33].forEach(function (seed) {
  var t0 = Date.now();
  var g = Chess.playGame(2, seed);
  var st = Chess.gameStatus(g);
  var secs = ((Date.now() - t0) / 1000).toFixed(1);
  check('seed ' + seed + ' ends legally (' + st.state + ', ' +
    g.history.length + ' moves, ' + secs + 's)',
    ['checkmate', 'stalemate', 'draw_50', 'draw_repetition', 'draw_material'].indexOf(st.state) >= 0);
  // Replay every move from scratch and verify each was legal.
  var replay = Chess.newGame();
  Chess.recordPosition(replay);
  var replayOk = true, replayErr = '';
  for (var i = 0; i < g.history.length; i++) {
    var san = g.history[i];
    var matches = Chess.legalMoves(replay).filter(function (m) {
      return Chess.moveToSAN(replay, m) === san;
    });
    if (matches.length !== 1) { replayOk = false; replayErr = 'move ' + (i + 1) + ' "' + san + '" matched ' + matches.length + ' legal moves'; break; }
    Chess.makeMove(replay, matches[0]);
  }
  check('seed ' + seed + ' replay: all ' + g.history.length + ' moves legal', replayOk, replayErr);
  check('seed ' + seed + ' replay ends the same way',
    JSON.stringify(Chess.gameStatus(replay)) === JSON.stringify(st));
});

console.log('Full AI game (depth 3, seed 5):');
var t1 = Date.now();
var g3 = Chess.playGame(3, 5);
var st3 = Chess.gameStatus(g3);
check('depth 3 ends legally (' + st3.state + ', ' + g3.history.length +
  ' moves, ' + ((Date.now() - t1) / 1000).toFixed(1) + 's)',
  ['checkmate', 'stalemate', 'draw_50', 'draw_repetition', 'draw_material'].indexOf(st3.state) >= 0);

console.log(failures === 0 ? '\nAll Node playtests passed.' : '\n' + failures + ' FAILURE(S).');
process.exit(failures === 0 ? 0 : 1);
