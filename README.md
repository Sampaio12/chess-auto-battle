# Chess Auto Battle ♞

Two AIs play a complete game of chess against each other — from the
first move to checkmate, stalemate or draw — with nothing but the
Python standard library and a single self-contained HTML file.

Watch it in your terminal, in a desktop window, or in the browser.
No accounts, no servers, no sound, no external assets.

## What it does

- **A complete chess engine written from scratch** (no `python-chess`,
  no external libraries): legal moves for every piece, check,
  checkmate, stalemate, castling on both sides, en passant, pawn
  promotion, the 50-move rule, threefold repetition and
  insufficient-material draws.
- **A real AI**: minimax with alpha-beta pruning (configurable depth),
  material evaluation with piece-square tables, and random
  tie-breaking — so every game plays out differently.
- **Three ways to watch**:
  - Terminal: animated Unicode board (`python main.py`)
  - Desktop window: tkinter GUI with play/pause, speed and step
    controls (`python gui.py`)
  - Browser: open `index.html` — a realistic wood/marble board with
    move highlighting, legal-move dots, captured-pieces trays, move
    history and a result banner. No build step, no internet needed.

## Rules covered

| Rule | Status |
| --- | --- |
| Legal moves for all pieces | ✅ |
| Check / checkmate / stalemate | ✅ |
| Castling (kingside + queenside, both colours) | ✅ |
| En passant | ✅ |
| Pawn promotion (queen, rook, bishop, knight) | ✅ |
| 50-move rule | ✅ |
| Threefold repetition | ✅ |
| Insufficient material (K vs K, K+B vs K, K+N vs K) | ✅ |
| Algebraic notation (SAN) with `+`, `#`, `O-O`, `x`, `=` | ✅ |

## How to watch a game

### Terminal (Python)

```bash
python main.py                 # one game, depth 2, 0.6s between moves
python main.py --depth 3       # stronger play (slower; depth 1-4)
python main.py --delay 0       # as fast as possible
python main.py --games 3       # three games in a row
python main.py --seed 42       # a reproducible game
python main.py --quiet         # only the final result
```

### Desktop GUI (tkinter, included with Python)

```bash
python gui.py                  # play/pause, speed slider, step-by-step
python gui.py --depth 3
```

Clicking a square in the GUI shows that piece's legal moves as dots.

### Browser

Just open `index.html` in any browser — double-click it or serve it:

```bash
python -m http.server 8000
# then visit http://localhost:8000
```

The game starts playing by itself. Use **Play/Pause**, **Step**,
**Restart**, the speed selector and the AI depth selector. Hover or
click any piece to identify it and see its legal moves; the last move
is highlighted, captured pieces are shown in the trays, and the full
move history is listed in algebraic notation.

## The AI

`ai.py` implements minimax with alpha-beta pruning, move ordering
(captures first) and a static evaluation of material plus
piece-square tables. Depth 2 plays a full game in a few seconds; depth 3 is slower.
Search depth is limited to 1-4 to prevent accidental runaway searches. Equal best moves are picked at
random, and moves that would repeat a position for the third time
(a draw) are penalised, so games stay varied and decisive.

## Project layout

```
chess-auto-battle/
├── chess.py          # the engine: rules, move generation, SAN, status
├── ai.py             # minimax + alpha-beta, evaluation, autoplay
├── main.py           # terminal CLI autoplay demo
├── gui.py            # tkinter GUI (play/pause, speed, step)
├── index.html        # browser game: JS engine + board UI, single file
├── playtest.js       # Node playtest for the JS engine
├── tests/
│   ├── test_chess.py # 55 engine tests
│   └── test_ai.py    # 13 AI + full-game tests
├── README.md
├── README-pt.md
└── LICENSE
```

The JavaScript engine in `index.html` mirrors the Python engine
move for move. `playtest.js` proves it: the same scripted lines
(Fool's mate, Scholar's mate, castling both sides, en passant,
promotion, stalemate) produce identical SAN, status and final board
in both languages, and full AI games are replayed move by move to
verify that no illegal move is ever made.

## Tests

Python (76 tests) and Node (35 checks):

```bash
python -m unittest discover -s tests -v
node playtest.js
```

The suite covers Fool's mate and Scholar's mate, castling on both
sides for both colours (including blocked, through-check and
rights-lost cases), en passant (including the one-move window),
promotion and underpromotion, stalemate, check detection, pinned
pieces, illegal-move rejection, threefold repetition, the 50-move
rule, mate-in-one solving by the AI, and full AI games replayed
from scratch to prove every move was legal.

## Honest limitations

- **Promotion is always to queen in autoplay** (the AI never
  underpromotes — it is never better at these depths). Underpromotion
  is still fully legal in the engine and tested.
- **No draw offers, no resignation, no clock.** The game ends only
  on checkmate, stalemate or a draw rule.
- **No human-vs-AI mode.** This is a spectator: two AIs play each
  other. The board is watch-only (clicking a piece only inspects
  its legal moves).
- **The AI is a hobby engine**, not a master: depth 2–3 with a
  simple material + piece-square evaluation. It plays legal,
  sensible chess and finishes real games, but it will miss deep
  tactics and sometimes shuffles pieces in quiet positions.
- **No PGN export (yet).** The move history is shown on screen and
  printed by the CLI, but not saved to a file.

## Requirements

- Python 3.8+ (standard library only)
- Node.js 14+ (only for `playtest.js`)
- A browser (only for `index.html`)

## License

MIT — see [LICENSE](LICENSE). Author: Marcelo Sampaio.
