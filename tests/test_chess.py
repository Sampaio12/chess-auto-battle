"""Unit tests for the chess engine (chess.py).

Run:  python -m unittest discover -s tests -v
"""

import unittest

from chess import Game, IllegalMove, parse_square, square_name


def game_from_board(rows, turn='w', castling=None, en_passant=None,
                    halfmove_clock=0):
    """Build a Game from 8 strings (rank 8 first), '.' = empty square."""
    g = Game()
    g.board = [[c if c != '.' else '' for c in row] for row in rows]
    g.turn = turn
    g.castling = {'K': False, 'Q': False, 'k': False, 'q': False}
    if castling:
        g.castling.update(castling)
    g.en_passant = parse_square(en_passant) if en_passant else None
    g.halfmove_clock = halfmove_clock
    g._position_counts = {}
    g._record_position()
    return g


def uci_moves(game):
    return {'%s%s%s' % (square_name(m[0], m[1]), square_name(m[2], m[3]),
                        (m[4] or '').lower()) for m in game.legal_moves()}


class TestInitialPosition(unittest.TestCase):
    def test_initial_legal_move_count(self):
        self.assertEqual(len(Game().legal_moves()), 20)

    def test_initial_board_pieces(self):
        g = Game()
        self.assertEqual(g.board[0], list('rnbqkbnr'))
        self.assertEqual(g.board[7], list('RNBQKBNR'))
        self.assertEqual(g.board[1], ['p'] * 8)
        self.assertEqual(g.board[6], ['P'] * 8)

    def test_turn_starts_white(self):
        self.assertEqual(Game().turn, 'w')

    def test_no_check_at_start(self):
        g = Game()
        self.assertFalse(g.is_in_check('w'))
        self.assertFalse(g.is_in_check('b'))


class TestPawnMoves(unittest.TestCase):
    def test_pawn_single_and_double_push(self):
        moves = uci_moves(Game())
        self.assertIn('e2e4', moves)
        self.assertIn('e2e3', moves)
        self.assertNotIn('e2e5', moves)

    def test_pawn_blocked_cannot_move(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '........',
            '....p...',
            '....P...',
            'K......k',
        ])
        self.assertNotIn('e2e3', uci_moves(g))
        self.assertNotIn('e2e4', uci_moves(g))

    def test_pawn_cannot_move_backwards(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '....P...',
            '........',
            '........',
            'K......k',
        ])
        self.assertNotIn('e4e3', uci_moves(g))

    def test_pawn_diagonal_capture(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '...p....',
            '....P...',
            '........',
            '........',
            'K......k',
        ])
        self.assertIn('e4d5', uci_moves(g))
        self.assertNotIn('e4f5', uci_moves(g))

    def test_pawn_cannot_capture_straight_ahead(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '....p...',
            '....P...',
            '........',
            '........',
            'K......k',
        ])
        self.assertNotIn('e4e5', uci_moves(g))


class TestPieceMoves(unittest.TestCase):
    def test_knight_moves_from_start(self):
        moves = uci_moves(Game())
        self.assertIn('g1f3', moves)
        self.assertIn('b1c3', moves)
        self.assertIn('g1h3', moves)
        self.assertNotIn('g1g3', moves)

    def test_knight_jumps_over_pieces(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            '...N....',
            'K......k',
        ])
        self.assertIn('d2b3', uci_moves(g))
        self.assertIn('d2f3', uci_moves(g))

    def test_bishop_blocked_by_own_pawns(self):
        moves = uci_moves(Game())
        self.assertNotIn('c1d2', moves)
        self.assertNotIn('f1e2', moves)

    def test_bishop_diagonal(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '...B....',
            '........',
            '........',
            '.......K',
        ])
        self.assertIn('d4h8', uci_moves(g))
        self.assertIn('d4a1', uci_moves(g))

    def test_rook_slides_and_stops_at_capture(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '...R.p..',
            '........',
            '........',
            'K......k',
        ])
        self.assertIn('d4f4', uci_moves(g))
        self.assertNotIn('d4g4', uci_moves(g))

    def test_queen_combines_rook_and_bishop(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '...Q....',
            '........',
            '........',
            'K......k',
        ])
        moves = uci_moves(g)
        self.assertIn('d4d8', moves)
        self.assertIn('d4h8', moves)
        self.assertIn('d4a4', moves)

    def test_king_one_square_any_direction(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '...K....',
            '........',
            '........',
            '.......k',
        ])
        moves = uci_moves(g)
        self.assertIn('d4d5', moves)
        self.assertIn('d4e5', moves)
        self.assertNotIn('d4d6', moves)


class TestCheckAndMate(unittest.TestCase):
    def test_check_detection(self):
        g = game_from_board([
            '....k...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....R.K.',
        ])
        self.assertTrue(g.is_in_check('b'))
        self.assertFalse(g.is_in_check('w'))

    def test_fools_mate(self):
        g = Game()
        for uci in ['f2f3', 'e7e5', 'g2g4', 'd8h4']:
            g.make_uci(uci)
        state, winner = g.status()
        self.assertEqual(state, 'checkmate')
        self.assertEqual(winner, 'b')
        self.assertEqual(g.result_string(), '0-1')
        self.assertEqual(g.move_history[-1], 'Qh4#')

    def test_scholars_mate(self):
        g = Game()
        for uci in ['e2e4', 'e7e5', 'f1c4', 'b8c6', 'd1h5', 'g8f6', 'h5f7']:
            g.make_uci(uci)
        state, winner = g.status()
        self.assertEqual(state, 'checkmate')
        self.assertEqual(winner, 'w')
        self.assertEqual(g.move_history[-1], 'Qxf7#')

    def test_stalemate(self):
        # Classic stalemate: black king on h8, white queen g6, white king f7.
        g = game_from_board([
            '.......k',
            '.....K..',
            '......Q.',
            '........',
            '........',
            '........',
            '........',
            '........',
        ], turn='b')
        state, winner = g.status()
        self.assertEqual(state, 'stalemate')
        self.assertIsNone(winner)
        self.assertEqual(g.result_string(), '1/2-1/2')

    def test_checkmate_status_requires_no_legal_moves(self):
        g = game_from_board([
            '.......k',
            '......Q.',
            '.....K..',
            '........',
            '........',
            '........',
            '........',
            '........',
        ], turn='b')
        self.assertEqual(g.status()[0], 'checkmate')

    def test_king_cannot_move_into_check(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '........',
            '....r...',
            '........',
            '....K..k',
        ])
        moves = uci_moves(g)
        self.assertNotIn('e1e2', moves)  # rook on e3 covers e2
        self.assertIn('e1d1', moves)

    def test_pinned_piece_cannot_move(self):
        # White rook on e2 is pinned to the king by the black rook on e8.
        g = game_from_board([
            '....r...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....R...',
            '....K..k',
        ])
        moves = uci_moves(g)
        self.assertNotIn('e2a2', moves)  # leaves king in check
        self.assertIn('e2e8', moves)     # capture the pinner is fine
        self.assertIn('e2e3', moves)     # staying on the file is fine

    def test_in_check_only_legal_replies(self):
        g = game_from_board([
            '....k...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....r...',
            '....K...',
        ], turn='w')
        self.assertTrue(g.is_in_check('w'))
        moves = uci_moves(g)
        self.assertIn('e1d1', moves)   # d1 is not attacked by the rook
        self.assertIn('e1e2', moves)   # capturing the undefended rook
        self.assertNotIn('e1f2', moves)  # f2 is on the rook's rank
        self.assertNotIn('e1d2', moves)  # d2 is on the rook's rank

    def test_double_check_only_king_moves(self):
        # Black queen on h4 and bishop on b4 both check the white king on e1.
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '.b.....q',
            '........',
            '........',
            '....K..k',
        ], turn='w')
        moves = g.legal_moves()
        self.assertTrue(all(g.board[m[0]][m[1]] == 'K' for m in moves))
        self.assertGreater(len(moves), 0)


class TestCastling(unittest.TestCase):
    def _clear_board(self, turn='w', castling=None):
        return game_from_board([
            'r...k..r',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            'R...K..R',
        ], turn=turn, castling=castling or {'K': True, 'Q': True, 'k': True, 'q': True})

    def test_castle_kingside_white(self):
        g = self._clear_board()
        san = g.make_uci('e1g1')
        self.assertEqual(san, 'O-O')
        self.assertEqual(g.board[7][6], 'K')
        self.assertEqual(g.board[7][5], 'R')

    def test_castle_queenside_white(self):
        g = self._clear_board()
        san = g.make_uci('e1c1')
        self.assertEqual(san, 'O-O-O')
        self.assertEqual(g.board[7][2], 'K')
        self.assertEqual(g.board[7][3], 'R')

    def test_castle_kingside_black(self):
        g = self._clear_board(turn='b')
        san = g.make_uci('e8g8')
        self.assertEqual(san, 'O-O')
        self.assertEqual(g.board[0][6], 'k')
        self.assertEqual(g.board[0][5], 'r')

    def test_castle_queenside_black(self):
        g = self._clear_board(turn='b')
        san = g.make_uci('e8c8')
        self.assertEqual(san, 'O-O-O')
        self.assertEqual(g.board[0][2], 'k')
        self.assertEqual(g.board[0][3], 'r')

    def test_castle_blocked_by_piece(self):
        g = game_from_board([
            'r...k..r',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            'R...KB.R',
        ], castling={'K': True, 'Q': True, 'k': True, 'q': True})
        moves = uci_moves(g)
        self.assertNotIn('e1g1', moves)  # bishop on f1 blocks kingside
        self.assertIn('e1c1', moves)

    def test_castle_through_check_illegal(self):
        g = game_from_board([
            '.....r..',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            'R...K..R',
        ], castling={'K': True, 'Q': True, 'k': True, 'q': True})
        self.assertNotIn('e1g1', uci_moves(g))  # rook on f8 attacks f1

    def test_castle_while_in_check_illegal(self):
        g = game_from_board([
            '....r...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            'R...K..R',
        ], castling={'K': True, 'Q': True, 'k': True, 'q': True})
        self.assertNotIn('e1g1', uci_moves(g))
        self.assertNotIn('e1c1', uci_moves(g))

    def test_rook_move_loses_castling_right(self):
        g = self._clear_board()
        g.make_uci('h1h2')
        g.make_uci('h8h7')
        g.make_uci('h2h1')
        g.make_uci('h7h8')
        self.assertNotIn('e1g1', uci_moves(g))
        self.assertIn('e1c1', uci_moves(g))

    def test_king_move_loses_castling_right(self):
        g = self._clear_board()
        g.make_uci('e1f1')
        g.make_uci('e8f8')
        g.make_uci('f1e1')
        g.make_uci('f8e8')
        self.assertNotIn('e1g1', uci_moves(g))
        self.assertNotIn('e1c1', uci_moves(g))


class TestEnPassant(unittest.TestCase):
    def test_en_passant_white(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '...pP...',
            '........',
            '........',
            '........',
            'K......k',
        ], en_passant='d6')
        self.assertIn('e5d6', uci_moves(g))
        g.make_uci('e5d6')
        self.assertEqual(g.board[3][3], '')  # black pawn on d5 is gone
        self.assertEqual(g.board[2][3], 'P')

    def test_en_passant_black(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '...Pp...',
            '........',
            '........',
            'K......k',
        ], turn='b', en_passant='d3')
        self.assertIn('e4d3', uci_moves(g))
        g.make_uci('e4d3')
        self.assertEqual(g.board[4][3], '')
        self.assertEqual(g.board[5][3], 'p')

    def test_en_passant_expires_after_one_move(self):
        g = Game()
        g.make_uci('e2e4')
        g.make_uci('a7a6')
        g.make_uci('e4e5')
        g.make_uci('d7d5')  # black double push: e.p. available now
        self.assertIn('e5d6', uci_moves(g))
        g.make_uci('h2h3')  # white plays something else
        g.make_uci('a6a5')
        self.assertNotIn('e5d6', uci_moves(g))  # window closed

    def test_en_passant_san_includes_capture(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '...pP...',
            '........',
            '........',
            '........',
            'K......k',
        ], en_passant='d6')
        san = g.make_uci('e5d6')
        self.assertEqual(san, 'exd6')


class TestPromotion(unittest.TestCase):
    def test_promotion_to_queen_white(self):
        g = game_from_board([
            '........',
            '....P...',
            '........',
            '........',
            '........',
            '........',
            '........',
            'K......k',
        ])
        san = g.make_uci('e7e8q')
        self.assertEqual(san, 'e8=Q')
        self.assertEqual(g.board[0][4], 'Q')

    def test_promotion_black(self):
        g = game_from_board([
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....p...',
            'K......k',
        ], turn='b')
        g.make_uci('e2e1q')
        self.assertEqual(g.board[7][4], 'q')

    def test_underpromotion_to_knight(self):
        g = game_from_board([
            '........',
            '....P...',
            '........',
            '........',
            '........',
            '........',
            '........',
            'K......k',
        ])
        g.make_uci('e7e8n')
        self.assertEqual(g.board[0][4], 'N')

    def test_promotion_is_mandatory_on_last_rank(self):
        g = game_from_board([
            '........',
            '....P...',
            '........',
            '........',
            '........',
            '........',
            '........',
            'K......k',
        ])
        moves = [m for m in g.legal_moves() if m[2] == 0 and m[3] == 4]
        self.assertEqual(len(moves), 4)  # Q, R, B, N
        self.assertTrue(all(m[4] for m in moves))


class TestDraws(unittest.TestCase):
    def test_fifty_move_rule(self):
        g = game_from_board([
            '.......k',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....K..R',
        ], halfmove_clock=100)
        self.assertEqual(g.status()[0], 'draw_50')
        self.assertEqual(g.result_string(), '1/2-1/2')

    def test_fifty_move_clock_resets_on_pawn_move(self):
        g = game_from_board([
            '........',
            '....p...',
            '........',
            '........',
            '........',
            '........',
            '....P...',
            'K......k',
        ], halfmove_clock=99)
        g.make_uci('e2e4')
        self.assertEqual(g.halfmove_clock, 0)

    def test_threefold_repetition(self):
        g = Game()
        for _ in range(2):
            g.make_uci('g1f3')
            g.make_uci('g8f6')
            g.make_uci('f3g1')
            g.make_uci('f6g8')
        self.assertEqual(g.status()[0], 'draw_repetition')

    def test_insufficient_material_king_vs_king(self):
        g = game_from_board([
            '....k...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....K...',
        ])
        self.assertEqual(g.status()[0], 'draw_material')

    def test_insufficient_material_king_bishop_vs_king(self):
        g = game_from_board([
            '....k...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            '..B.K...',
        ])
        self.assertEqual(g.status()[0], 'draw_material')


class TestLegality(unittest.TestCase):
    def test_illegal_move_empty_square(self):
        with self.assertRaises(IllegalMove):
            Game().make_uci('e4e5')

    def test_illegal_move_wrong_colour(self):
        with self.assertRaises(IllegalMove):
            Game().make_uci('e7e5')

    def test_illegal_move_knight_like_bishop(self):
        with self.assertRaises(IllegalMove):
            Game().make_uci('g1g3')

    def test_illegal_move_leaves_king_in_check(self):
        g = game_from_board([
            '....r...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....R...',
            '....K..k',
        ])
        with self.assertRaises(IllegalMove):
            g.make_uci('e2a2')

    def test_illegal_move_bad_string(self):
        with self.assertRaises(IllegalMove):
            Game().make_uci('zz')

    def test_move_history_and_result(self):
        g = Game()
        g.make_uci('e2e4')
        g.make_uci('e7e5')
        self.assertEqual(g.move_history, ['e4', 'e5'])
        self.assertEqual(g.result_string(), '*')

    def test_clone_is_independent(self):
        g = Game()
        clone = g.clone()
        clone.make_uci('e2e4')
        self.assertEqual(g.board[6][4], 'P')
        self.assertEqual(clone.board[4][4], 'P')

    def test_captured_pieces(self):
        g = Game()
        g.make_uci('e2e4')
        g.make_uci('d7d5')
        g.make_uci('e4d5')
        white_lost, black_lost = g.captured_pieces()
        self.assertEqual(white_lost, [])
        self.assertEqual(black_lost, ['p'])


class TestSAN(unittest.TestCase):
    def test_capture_san(self):
        g = Game()
        g.make_uci('e2e4')
        g.make_uci('d7d5')
        san = g.make_uci('e4d5')
        self.assertEqual(san, 'exd5')

    def test_check_san(self):
        g = game_from_board([
            '....k...',
            '........',
            '........',
            '........',
            '........',
            '........',
            '........',
            '....R.K.',
        ])
        san = g.make_uci('e1e2')
        self.assertTrue(san.endswith('+'))


class TestInputValidationAndRepetitionIdentity(unittest.TestCase):
    def test_parse_square_rejects_malformed_coordinates(self):
        for value in ('', 'a0', 'i4', 'e9', 'e44', None, 4):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_square(value)

    def test_make_uci_rejects_malformed_coordinates_and_suffixes(self):
        for value in ('', 'a0e4', 'z2e4', 'e2e4x', 'e2e4qq', 'e2'):
            with self.subTest(value=value):
                with self.assertRaises(IllegalMove):
                    Game().make_uci(value)

    def test_en_passant_target_omitted_without_legal_capture(self):
        g = Game()
        g.en_passant = parse_square('d6')
        self.assertTrue(g._position_key().endswith(' -'))

    def test_en_passant_target_included_when_capture_is_legal(self):
        g = Game()
        g.board[3][4] = 'P'  # white pawn e5
        g.board[3][3] = 'p'  # black pawn d5
        g.en_passant = parse_square('d6')
        self.assertTrue(g._position_key().endswith(' d6'))

    def test_pinned_en_passant_capture_does_not_change_repetition_key(self):
        g = game_from_board([
            '....r..k',
            '........',
            '........',
            '...pP...',
            '........',
            '........',
            '........',
            '....K...',
        ], turn='w', en_passant='d6')
        self.assertTrue(g._position_key().endswith(' -'))


if __name__ == '__main__':
    unittest.main()
