"""Chess Auto Battle — AI opponent.

Minimax with alpha-beta pruning, material + piece-square-table
evaluation, and random tie-breaking between equally good moves so
every game plays out differently.
"""

import random

from chess import PIECE_VALUES, WHITE, BLACK, piece_color

# Piece-square tables, from White's point of view (row 0 = rank 8).
# Values are small nudges on top of material; classic tables.
PAWN_TABLE = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [50, 50, 50, 50, 50, 50, 50, 50],
    [10, 10, 20, 30, 30, 20, 10, 10],
    [5, 5, 10, 25, 25, 10, 5, 5],
    [0, 0, 0, 20, 20, 0, 0, 0],
    [5, -5, -10, 0, 0, -10, -5, 5],
    [5, 10, 10, -20, -20, 10, 10, 5],
    [0, 0, 0, 0, 0, 0, 0, 0],
]
KNIGHT_TABLE = [
    [-50, -40, -30, -30, -30, -30, -40, -50],
    [-40, -20, 0, 0, 0, 0, -20, -40],
    [-30, 0, 10, 15, 15, 10, 0, -30],
    [-30, 5, 15, 20, 20, 15, 5, -30],
    [-30, 0, 15, 20, 20, 15, 0, -30],
    [-30, 5, 10, 15, 15, 10, 5, -30],
    [-40, -20, 0, 5, 5, 0, -20, -40],
    [-50, -40, -30, -30, -30, -30, -40, -50],
]
BISHOP_TABLE = [
    [-20, -10, -10, -10, -10, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 5, 10, 10, 5, 0, -10],
    [-10, 5, 5, 10, 10, 5, 5, -10],
    [-10, 0, 10, 10, 10, 10, 0, -10],
    [-10, 10, 10, 10, 10, 10, 10, -10],
    [-10, 5, 0, 0, 0, 0, 5, -10],
    [-20, -10, -10, -10, -10, -10, -10, -20],
]
ROOK_TABLE = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [5, 10, 10, 10, 10, 10, 10, 5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [0, 0, 0, 5, 5, 0, 0, 0],
]
QUEEN_TABLE = [
    [-20, -10, -10, -5, -5, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 5, 5, 5, 5, 0, -10],
    [-5, 0, 5, 5, 5, 5, 0, -5],
    [0, 0, 5, 5, 5, 5, 0, -5],
    [-10, 5, 5, 5, 5, 5, 0, -10],
    [-10, 0, 5, 0, 0, 0, 0, -10],
    [-20, -10, -10, -5, -5, -10, -10, -20],
]
KING_MIDGAME_TABLE = [
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-20, -30, -30, -40, -40, -30, -30, -20],
    [-10, -20, -20, -20, -20, -20, -20, -10],
    [20, 20, 0, 0, 0, 0, 20, 20],
    [20, 30, 10, 0, 0, 10, 30, 20],
]

TABLES = {
    'P': PAWN_TABLE, 'N': KNIGHT_TABLE, 'B': BISHOP_TABLE,
    'R': ROOK_TABLE, 'Q': QUEEN_TABLE, 'K': KING_MIDGAME_TABLE,
}

MATE_SCORE = 100000
MAX_SEARCH_DEPTH = 4


def _validate_depth(depth):
    if (not isinstance(depth, int) or isinstance(depth, bool)
            or not 1 <= depth <= MAX_SEARCH_DEPTH):
        raise ValueError('depth must be an integer between 1 and %d' % MAX_SEARCH_DEPTH)


def _material_score(game):
    """Material + piece-square tables, from White's perspective."""
    score = 0
    for r in range(8):
        for c in range(8):
            piece = game.board[r][c]
            if not piece:
                continue
            kind = piece.upper()
            value = PIECE_VALUES[kind]
            if piece_color(piece) == WHITE:
                value += TABLES[kind][r][c]
                score += value
            else:
                value += TABLES[kind][7 - r][c]
                score -= value
    return score


def _leaf_eval(game, ply=0):
    """Fast leaf evaluation: material + piece-square tables.

    Skips the full game-over check for speed (the search tree handles
    mate/stalemate at internal nodes). Only a mate already on the board
    — side to move in check with no legal move — is scored, and the
    50-move rule is honoured. A leaf stalemate is scored by material
    instead of 0; that is rare and costs almost nothing in practice.
    """
    if game.is_in_check(game.turn) and not game.legal_moves():
        mate = MATE_SCORE - ply
        return -mate if game.turn == WHITE else mate
    if game.halfmove_clock >= 100:
        return 0
    return _material_score(game)


def evaluate(game, ply=0):
    """Full evaluation from White's perspective (positive = White better).

    Honours every game-over state; used by tests and by callers that
    need an exact score. The search itself uses the faster _leaf_eval.
    """
    state, winner = game.status()
    if state == 'checkmate':
        # Side to move is mated; prefer faster mates (smaller ply).
        mate_in = MATE_SCORE - ply
        return mate_in if winner == WHITE else -mate_in
    if state != 'playing':
        return 0
    return _material_score(game)


def _order_moves(game, moves):
    """Cheap move ordering: captures first (MVV-LVA-ish), then the rest."""
    def key(move):
        target = game.board[move[2]][move[3]]
        if target:
            return -PIECE_VALUES[target.upper()]
        if move[4]:
            return -PIECE_VALUES[move[4].upper()]
        return 0
    return sorted(moves, key=key)


def _minimax(game, depth, alpha, beta, ply=0):
    if depth == 0:
        return _leaf_eval(game, ply)
    moves = _order_moves(game, game.legal_moves())
    if not moves:
        if game.is_in_check(game.turn):
            mate = MATE_SCORE - ply
            return -mate if game.turn == WHITE else mate
        return 0  # stalemate
    if game.halfmove_clock >= 100:
        return 0  # 50-move draw
    if game.turn == WHITE:  # maximizing
        best = -MATE_SCORE - 1
        for move in moves:
            undo = game._apply_move(move)
            score = _minimax(game, depth - 1, alpha, beta, ply + 1)
            game._undo_move(undo)
            best = max(best, score)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best
    best = MATE_SCORE + 1  # minimizing
    for move in moves:
        undo = game._apply_move(move)
        score = _minimax(game, depth - 1, alpha, beta, ply + 1)
        game._undo_move(undo)
        best = min(best, score)
        beta = min(beta, best)
        if beta <= alpha:
            break
    return best


def best_move(game, depth=2, rng=None):
    """Return the best move for the side to move, or None if the game is over.

    Ties are broken at random so games vary from run to run.
    """
    _validate_depth(depth)
    rng = random if rng is None else rng
    moves = game.legal_moves()
    if not moves:
        return None
    moves = _order_moves(game, moves)
    rng.shuffle(moves)  # random tie-breaking: equal scores keep random order
    maximizing = game.turn == WHITE
    best_score = -MATE_SCORE - 1 if maximizing else MATE_SCORE + 1
    best = []
    for move in moves:
        undo = game._apply_move(move)
        score = _minimax(game, depth - 1, -MATE_SCORE - 1, MATE_SCORE + 1, 1)
        # Repeating a position for the third time draws the game, so the
        # AI steers away from it unless it is clearly the best move.
        repeats = game._position_counts.get(game._position_key(), 0) >= 2
        if repeats:
            score += -25 if maximizing else 25
        game._undo_move(undo)
        if maximizing:
            if score > best_score:
                best_score, best = score, [move]
            elif score == best_score:
                best.append(move)
        else:
            if score < best_score:
                best_score, best = score, [move]
            elif score == best_score:
                best.append(move)
    return rng.choice(best)


def play_game(depth=2, max_moves=400, seed=None, verbose=False):
    """Play a full AI-vs-AI game. Returns the finished Game."""
    from chess import Game
    _validate_depth(depth)
    if (not isinstance(max_moves, int) or isinstance(max_moves, bool)
            or max_moves < 1):
        raise ValueError('max_moves must be a positive integer')
    rng = random.Random(seed) if seed is not None else random
    game = Game()
    while not game.is_game_over() and len(game.move_history) < max_moves:
        move = best_move(game, depth=depth, rng=rng)
        if move is None:
            break
        san = game.make_move(move)
        if verbose:
            print('%d. %s' % (game.fullmove_number, san))
    return game
