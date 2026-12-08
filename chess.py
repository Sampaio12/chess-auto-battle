"""Chess Auto Battle — full chess engine, pure Python stdlib.

Implements the complete rules of chess from scratch:
legal moves for every piece, check, checkmate, stalemate, castling
(kingside and queenside, both colours), en passant, pawn promotion
(to queen, rook, bishop or knight), the 50-move rule, threefold
repetition and insufficient-material draws.

Board representation: an 8x8 list of lists. Row 0 is rank 8, row 7
is rank 1. A square holds one character: 'P','N','B','R','Q','K'
for White, lowercase for Black, or '' for empty.

A move is a tuple (from_row, from_col, to_row, to_col, promotion)
where promotion is one of 'Q','R','B','N' (always given in the
mover's case) or None.
"""

WHITE = 'w'
BLACK = 'b'

PIECE_VALUES = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 0}

KNIGHT_OFFSETS = [(-2, -1), (-2, 1), (-1, -2), (-1, 2),
                  (1, -2), (1, 2), (2, -1), (2, 1)]
KING_OFFSETS = [(-1, -1), (-1, 0), (-1, 1), (0, -1),
                (0, 1), (1, -1), (1, 0), (1, 1)]
BISHOP_DIRS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
ROOK_DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
QUEEN_DIRS = BISHOP_DIRS + ROOK_DIRS


def opponent(color):
    return BLACK if color == WHITE else WHITE


def piece_color(piece):
    if not piece:
        return None
    return WHITE if piece.isupper() else BLACK


def square_name(row, col):
    return chr(ord('a') + col) + str(8 - row)


def parse_square(name):
    if (not isinstance(name, str) or len(name) != 2
            or name[0].lower() not in 'abcdefgh'
            or name[1] not in '12345678'):
        raise ValueError('Invalid chess square: %r' % (name,))
    return 8 - int(name[1]), ord(name[0].lower()) - ord('a')


def initial_board():
    back = ['R', 'N', 'B', 'Q', 'K', 'B', 'N', 'R']
    board = [[c.lower() for c in back],
             ['p'] * 8,
             [''] * 8,
             [''] * 8,
             [''] * 8,
             [''] * 8,
             ['P'] * 8,
             back[:]]
    return board


class IllegalMove(Exception):
    """Raised when a move is attempted that is not legal."""


class Game:
    """A single chess game: board, turn, castling rights, clocks."""

    def __init__(self):
        self.board = initial_board()
        self.turn = WHITE
        # Castling rights: K/Q white kingside/queenside, k/q black.
        self.castling = {'K': True, 'Q': True, 'k': True, 'q': True}
        self.en_passant = None  # (row, col) square that can be captured e.p.
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self.move_history = []   # SAN strings
        self._position_counts = {}
        self._record_position()

    # -- state helpers -------------------------------------------------
    def clone(self):
        g = Game.__new__(Game)
        g.board = [row[:] for row in self.board]
        g.turn = self.turn
        g.castling = dict(self.castling)
        g.en_passant = self.en_passant
        g.halfmove_clock = self.halfmove_clock
        g.fullmove_number = self.fullmove_number
        g.move_history = list(self.move_history)
        g._position_counts = dict(self._position_counts)
        return g

    def _position_key(self):
        rows = []
        for row in self.board:
            rows.append(''.join(p if p else '.' for p in row))
        rights = ''.join(k for k in 'KQkq' if self.castling[k]) or '-'
        # FIDE repetition identity includes an en-passant target only when
        # the side to move has at least one legal en-passant capture.
        ep = '-'
        if self.en_passant:
            ep_row, ep_col = self.en_passant
            moving_color = self.turn
            source_row = ep_row + (1 if moving_color == WHITE else -1)
            moving_pawn = 'P' if moving_color == WHITE else 'p'
            captured_pawn = 'p' if moving_color == WHITE else 'P'
            for source_col in (ep_col - 1, ep_col + 1):
                if not (0 <= source_row < 8 and 0 <= source_col < 8):
                    continue
                if (self.board[source_row][source_col] != moving_pawn
                        or self.board[source_row][ep_col] != captured_pawn):
                    continue
                move = (source_row, source_col, ep_row, ep_col, None)
                undo = self._apply_move(move)
                legal_ep = not self.is_in_check(moving_color)
                self._undo_move(undo)
                if legal_ep:
                    ep = square_name(ep_row, ep_col)
                    break
        return '/'.join(rows) + ' ' + self.turn + ' ' + rights + ' ' + ep

    def _record_position(self):
        key = self._position_key()
        self._position_counts[key] = self._position_counts.get(key, 0) + 1

    def find_king(self, color):
        target = 'K' if color == WHITE else 'k'
        for r in range(8):
            for c in range(8):
                if self.board[r][c] == target:
                    return (r, c)
        return None

    # -- attack detection ----------------------------------------------
    def is_square_attacked(self, row, col, by_color):
        b = self.board
        # Pawns
        pawn = 'P' if by_color == WHITE else 'p'
        direction = 1 if by_color == WHITE else -1  # pawns attack "down" the board from their side
        # A white pawn on (r+1, c±1) attacks (r, c); a black pawn on (r-1, c±1).
        pr = row + direction
        for dc in (-1, 1):
            pc = col + dc
            if 0 <= pr < 8 and 0 <= pc < 8 and b[pr][pc] == pawn:
                return True
        # Knights
        knight = 'N' if by_color == WHITE else 'n'
        for dr, dc in KNIGHT_OFFSETS:
            r, c = row + dr, col + dc
            if 0 <= r < 8 and 0 <= c < 8 and b[r][c] == knight:
                return True
        # King
        king = 'K' if by_color == WHITE else 'k'
        for dr, dc in KING_OFFSETS:
            r, c = row + dr, col + dc
            if 0 <= r < 8 and 0 <= c < 8 and b[r][c] == king:
                return True
        # Sliding pieces
        for dr, dc in BISHOP_DIRS:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                p = b[r][c]
                if p:
                    if piece_color(p) == by_color and p.upper() in ('B', 'Q'):
                        return True
                    break
                r += dr
                c += dc
        for dr, dc in ROOK_DIRS:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                p = b[r][c]
                if p:
                    if piece_color(p) == by_color and p.upper() in ('R', 'Q'):
                        return True
                    break
                r += dr
                c += dc
        return False

    def is_in_check(self, color):
        king = self.find_king(color)
        if king is None:
            return False
        return self.is_square_attacked(king[0], king[1], opponent(color))

    # -- move generation ------------------------------------------------
    def _pawn_moves(self, row, col, color, moves):
        b = self.board
        direction = -1 if color == WHITE else 1
        start_row = 6 if color == WHITE else 1
        last_row = 0 if color == WHITE else 7
        promo_pieces = ('Q', 'R', 'B', 'N') if color == WHITE else ('q', 'r', 'b', 'n')

        def add(r, c, promo=False):
            if promo:
                for p in promo_pieces:
                    moves.append((row, col, r, c, p))
            else:
                moves.append((row, col, r, c, None))

        one = row + direction
        if 0 <= one < 8 and not b[one][col]:
            add(one, col, promo=(one == last_row))
            two = row + 2 * direction
            if row == start_row and not b[two][col]:
                moves.append((row, col, two, col, None))
        for dc in (-1, 1):
            c = col + dc
            if not (0 <= c < 8 and 0 <= one < 8):
                continue
            target = b[one][c]
            if target and piece_color(target) != color:
                add(one, c, promo=(one == last_row))
            elif self.en_passant == (one, c):
                moves.append((row, col, one, c, None))

    def _slide_moves(self, row, col, color, directions, moves):
        b = self.board
        for dr, dc in directions:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                target = b[r][c]
                if not target:
                    moves.append((row, col, r, c, None))
                else:
                    if piece_color(target) != color:
                        moves.append((row, col, r, c, None))
                    break
                r += dr
                c += dc

    def _pseudo_moves_for(self, row, col):
        """Pseudo-legal moves for the piece on (row, col); ignores check."""
        piece = self.board[row][col]
        if not piece:
            return []
        color = piece_color(piece)
        kind = piece.upper()
        moves = []
        if kind == 'P':
            self._pawn_moves(row, col, color, moves)
        elif kind == 'N':
            for dr, dc in KNIGHT_OFFSETS:
                r, c = row + dr, col + dc
                if 0 <= r < 8 and 0 <= c < 8:
                    target = self.board[r][c]
                    if not target or piece_color(target) != color:
                        moves.append((row, col, r, c, None))
        elif kind == 'B':
            self._slide_moves(row, col, color, BISHOP_DIRS, moves)
        elif kind == 'R':
            self._slide_moves(row, col, color, ROOK_DIRS, moves)
        elif kind == 'Q':
            self._slide_moves(row, col, color, QUEEN_DIRS, moves)
        elif kind == 'K':
            for dr, dc in KING_OFFSETS:
                r, c = row + dr, col + dc
                if 0 <= r < 8 and 0 <= c < 8:
                    target = self.board[r][c]
                    if not target or piece_color(target) != color:
                        moves.append((row, col, r, c, None))
            moves.extend(self._castling_moves(row, col, color))
        return moves

    def _castling_moves(self, row, col, color):
        moves = []
        if color == WHITE and (row, col) == (7, 4):
            if self.castling['K'] and not self.board[7][5] and not self.board[7][6] \
                    and self.board[7][7] == 'R' \
                    and not self.is_square_attacked(7, 4, BLACK) \
                    and not self.is_square_attacked(7, 5, BLACK) \
                    and not self.is_square_attacked(7, 6, BLACK):
                moves.append((7, 4, 7, 6, None))
            if self.castling['Q'] and not self.board[7][3] and not self.board[7][2] \
                    and not self.board[7][1] and self.board[7][0] == 'R' \
                    and not self.is_square_attacked(7, 4, BLACK) \
                    and not self.is_square_attacked(7, 3, BLACK) \
                    and not self.is_square_attacked(7, 2, BLACK):
                moves.append((7, 4, 7, 2, None))
        elif color == BLACK and (row, col) == (0, 4):
            if self.castling['k'] and not self.board[0][5] and not self.board[0][6] \
                    and self.board[0][7] == 'r' \
                    and not self.is_square_attacked(0, 4, WHITE) \
                    and not self.is_square_attacked(0, 5, WHITE) \
                    and not self.is_square_attacked(0, 6, WHITE):
                moves.append((0, 4, 0, 6, None))
            if self.castling['q'] and not self.board[0][3] and not self.board[0][2] \
                    and not self.board[0][1] and self.board[0][0] == 'r' \
                    and not self.is_square_attacked(0, 4, WHITE) \
                    and not self.is_square_attacked(0, 3, WHITE) \
                    and not self.is_square_attacked(0, 2, WHITE):
                moves.append((0, 4, 0, 2, None))
        return moves

    def pseudo_legal_moves(self, color=None):
        color = color or self.turn
        moves = []
        for r in range(8):
            for c in range(8):
                if self.board[r][c] and piece_color(self.board[r][c]) == color:
                    moves.extend(self._pseudo_moves_for(r, c))
        return moves

    def legal_moves(self, color=None):
        """All fully legal moves for `color` (king never left in check)."""
        color = color or self.turn
        legal = []
        for move in self.pseudo_legal_moves(color):
            undo = self._apply_move(move)
            if not self.is_in_check(color):
                legal.append(move)
            self._undo_move(undo)
        return legal

    # -- applying moves --------------------------------------------------
    def _apply_move(self, move):
        """Apply a move to the board without legality checks or history.

        Returns an undo record that _undo_move() can use to restore the
        exact previous state. Used by the search to avoid full clones.
        """
        fr, fc, tr, tc, promo = move
        piece = self.board[fr][fc]
        color = piece_color(piece)
        captured = self.board[tr][tc]
        captured_square = (tr, tc)
        rook_from = rook_to = None

        # En passant capture: the captured pawn sits beside the mover.
        if piece.upper() == 'P' and self.en_passant == (tr, tc) and not captured:
            captured_square = (fr, tc)
            captured = self.board[fr][tc]
            self.board[fr][tc] = ''

        # Castling: move the rook too.
        if piece.upper() == 'K' and abs(tc - fc) == 2:
            if tc == 6:  # kingside
                rook_from, rook_to = (tr, 7), (tr, 5)
            else:        # queenside
                rook_from, rook_to = (tr, 0), (tr, 3)
            self.board[rook_to[0]][rook_to[1]] = self.board[rook_from[0]][rook_from[1]]
            self.board[rook_from[0]][rook_from[1]] = ''

        undo = (move, piece, captured, captured_square, rook_from, rook_to,
                dict(self.castling), self.en_passant, self.halfmove_clock,
                self.fullmove_number, self.turn)

        self.board[fr][fc] = ''
        self.board[tr][tc] = promo if promo else piece

        # Update castling rights.
        if piece == 'K':
            self.castling['K'] = self.castling['Q'] = False
        elif piece == 'k':
            self.castling['k'] = self.castling['q'] = False
        if (fr, fc) == (7, 0) or (tr, tc) == (7, 0):
            self.castling['Q'] = False
        if (fr, fc) == (7, 7) or (tr, tc) == (7, 7):
            self.castling['K'] = False
        if (fr, fc) == (0, 0) or (tr, tc) == (0, 0):
            self.castling['q'] = False
        if (fr, fc) == (0, 7) or (tr, tc) == (0, 7):
            self.castling['k'] = False

        # En passant target: only after a two-square pawn push.
        if piece.upper() == 'P' and abs(tr - fr) == 2:
            self.en_passant = ((fr + tr) // 2, fc)
        else:
            self.en_passant = None

        # Halfmove clock resets on pawn moves and captures.
        if piece.upper() == 'P' or captured:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        if color == BLACK:
            self.fullmove_number += 1
        self.turn = opponent(color)
        return undo

    def _undo_move(self, undo):
        """Restore the state saved by _apply_move()."""
        (move, piece, captured, captured_square, rook_from, rook_to,
         prev_castling, prev_ep, prev_halfmove, prev_fullmove,
         prev_turn) = undo
        fr, fc, tr, tc, _promo = move
        self.board[fr][fc] = piece
        self.board[tr][tc] = ''
        if captured:
            cr, cc = captured_square
            self.board[cr][cc] = captured
        if rook_from is not None:
            self.board[rook_from[0]][rook_from[1]] = self.board[rook_to[0]][rook_to[1]]
            self.board[rook_to[0]][rook_to[1]] = ''
        self.castling = prev_castling
        self.en_passant = prev_ep
        self.halfmove_clock = prev_halfmove
        self.fullmove_number = prev_fullmove
        self.turn = prev_turn

    def make_move(self, move):
        """Play a legal move; raises IllegalMove otherwise. Returns SAN."""
        if move not in self.legal_moves():
            raise IllegalMove('Illegal move: %s' % (move,))
        san = self.move_to_san(move)
        self._apply_move(move)
        self.move_history.append(san)
        self._record_position()
        return san

    def make_uci(self, uci):
        """Play a move given in UCI-ish form, e.g. 'e2e4' or 'e7e8q'."""
        if (not isinstance(uci, str) or len(uci) not in (4, 5)
                or uci[0].lower() not in 'abcdefgh'
                or uci[1] not in '12345678'
                or uci[2].lower() not in 'abcdefgh'
                or uci[3] not in '12345678'
                or (len(uci) == 5 and uci[4].lower() not in 'qrbn')):
            raise IllegalMove('Bad move string: %r' % (uci,))
        fr, fc = parse_square(uci[0:2])
        tr, tc = parse_square(uci[2:4])
        promo = uci[4].upper() if len(uci) > 4 else None
        piece = self.board[fr][fc]
        if promo and piece and piece_color(piece) == BLACK:
            promo = promo.lower()
        # Default promotion to queen when none is specified.
        if not promo and piece and piece.upper() == 'P' and tr in (0, 7):
            promo = 'Q' if piece_color(piece) == WHITE else 'q'
        candidates = [m for m in self.legal_moves()
                      if m[0] == fr and m[1] == fc and m[2] == tr and m[3] == tc]
        if not candidates:
            raise IllegalMove('Illegal move: %s' % uci)
        if promo:
            match = [m for m in candidates if m[4] == promo]
            if not match:
                raise IllegalMove('Illegal promotion: %s' % uci)
            return self.make_move(match[0])
        if len(candidates) > 1:  # several promotions: default to queen
            queen = [m for m in candidates if m[4] and m[4].upper() == 'Q']
            return self.make_move(queen[0] if queen else candidates[0])
        return self.make_move(candidates[0])

    # -- notation ---------------------------------------------------------
    def move_to_san(self, move):
        fr, fc, tr, tc, promo = move
        piece = self.board[fr][fc]
        kind = piece.upper()
        target = self.board[tr][tc]
        is_capture = bool(target) or (kind == 'P' and self.en_passant == (tr, tc))
        is_castle_k = kind == 'K' and tc - fc == 2
        is_castle_q = kind == 'K' and tc - fc == -2
        if is_castle_k:
            san = 'O-O'
        elif is_castle_q:
            san = 'O-O-O'
        else:
            if kind == 'P':
                san = ''
                if is_capture:
                    san += chr(ord('a') + fc) + 'x'
                san += square_name(tr, tc)
                if promo:
                    san += '=' + promo.upper()
            else:
                # Disambiguation: other same-kind pieces that can also move here.
                others = []
                for m in self.pseudo_legal_moves(self.turn):
                    if m == move:
                        continue
                    if m[2] == tr and m[3] == tc and self.board[m[0]][m[1]] == piece:
                        child = self.clone()
                        child._apply_move(m)
                        if not child.is_in_check(self.turn):
                            others.append(m)
                san = kind
                if others:
                    same_file = any(m[1] == fc for m in others)
                    same_rank = any(m[0] == fr for m in others)
                    if not same_file:
                        san += chr(ord('a') + fc)
                    elif not same_rank:
                        san += str(8 - fr)
                    else:
                        san += square_name(fr, fc)
                if is_capture:
                    san += 'x'
                san += square_name(tr, tc)
        child = self.clone()
        child._apply_move(move)
        if child.is_in_check(opponent(self.turn)):
            if not child.legal_moves(opponent(self.turn)):
                san += '#'
            else:
                san += '+'
        return san

    # -- game status -------------------------------------------------------
    def insufficient_material(self):
        pieces = [p for row in self.board for p in row if p]
        if len(pieces) == 2:
            return True  # king vs king
        if len(pieces) == 3:
            return any(p.upper() in ('B', 'N') for p in pieces)
        return False

    def status(self):
        """Return (state, winner) where state is one of:
        'playing', 'checkmate', 'stalemate', 'draw_50',
        'draw_repetition', 'draw_material'. Winner is 'w'/'b'/None."""
        moves = self.legal_moves()
        in_check = self.is_in_check(self.turn)
        if not moves:
            if in_check:
                return ('checkmate', opponent(self.turn))
            return ('stalemate', None)
        if self.halfmove_clock >= 100:
            return ('draw_50', None)
        if self._position_counts.get(self._position_key(), 0) >= 3:
            return ('draw_repetition', None)
        if self.insufficient_material():
            return ('draw_material', None)
        return ('playing', None)

    def is_game_over(self):
        return self.status()[0] != 'playing'

    def result_string(self):
        state, winner = self.status()
        if state == 'checkmate':
            return '1-0' if winner == WHITE else '0-1'
        if state in ('stalemate', 'draw_50', 'draw_repetition', 'draw_material'):
            return '1/2-1/2'
        return '*'

    # -- rendering ----------------------------------------------------------
    def ascii_board(self):
        glyphs = {'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
                  'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'}
        lines = []
        for r in range(8):
            cells = []
            for c in range(8):
                p = self.board[r][c]
                cells.append(glyphs.get(p, '·'))
            lines.append('%d  %s' % (8 - r, ' '.join(cells)))
        lines.append('   a b c d e f g h')
        return '\n'.join(lines)

    def captured_pieces(self):
        """Return (white_captured, black_captured): pieces each side lost."""
        start = {'P': 8, 'N': 2, 'B': 2, 'R': 2, 'Q': 1, 'K': 1}
        counts = {'w': dict(start), 'b': dict(start)}
        for row in self.board:
            for p in row:
                if p:
                    counts[piece_color(p)][p.upper()] -= 1
        white_lost = []  # white pieces that were captured (uppercase)
        black_lost = []  # black pieces that were captured (lowercase)
        for kind, n in counts['w'].items():
            white_lost.extend([kind] * n)
        for kind, n in counts['b'].items():
            black_lost.extend([kind.lower()] * n)
        return white_lost, black_lost
