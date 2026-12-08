"""Unit tests for the AI (ai.py) and full autoplay games.

Run:  python -m unittest discover -s tests -v
"""

import time
import unittest

from ai import best_move, evaluate, play_game
from chess import Game


class TestEvaluation(unittest.TestCase):
    def test_start_position_is_balanced(self):
        self.assertEqual(evaluate(Game()), 0)

    def test_material_advantage_is_positive(self):
        g = Game()
        g.make_uci('e2e4')
        g.make_uci('d7d5')
        g.make_uci('e4d5')  # white wins a pawn
        self.assertGreater(evaluate(g), 50)

    def test_checkmate_score_is_huge(self):
        g = Game()
        for uci in ['f2f3', 'e7e5', 'g2g4', 'd8h4']:
            g.make_uci(uci)
        self.assertLess(evaluate(g), -90000)  # black mated white

    def test_stalemate_evaluates_zero(self):
        from tests.test_chess import game_from_board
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
        self.assertEqual(evaluate(g), 0)


class TestBestMove(unittest.TestCase):
    def test_finds_mate_in_one(self):
        # White to move: Qxf7# is mate in one (Scholar's mate position).
        g2 = Game()
        for uci in ['e2e4', 'e7e5', 'f1c4', 'b8c6', 'd1h5', 'g8f6']:
            g2.make_uci(uci)
        move = best_move(g2, depth=2)
        self.assertIsNotNone(move)
        san = g2.make_move(move)
        self.assertEqual(san, 'Qxf7#')

    def test_returns_none_when_game_over(self):
        g = Game()
        for uci in ['f2f3', 'e7e5', 'g2g4', 'd8h4']:
            g.make_uci(uci)
        self.assertIsNone(best_move(g, depth=2))

    def test_returns_a_legal_move(self):
        g = Game()
        move = best_move(g, depth=2)
        self.assertIn(move, g.legal_moves())

    def test_random_tie_break_varies_opening(self):
        openings = set()
        for _ in range(10):
            g = Game()
            move = best_move(g, depth=1)
            openings.add(move)
        # Depth-1 from the start has several equally scored moves;
        # random tie-breaking should not always pick the same one.
        self.assertGreater(len(openings), 1)


class TestFullGames(unittest.TestCase):
    def test_full_game_depth2_finishes_legally(self):
        game = play_game(depth=2, seed=42)
        state, winner = game.status()
        self.assertIn(state, ('checkmate', 'stalemate', 'draw_50',
                              'draw_repetition', 'draw_material'))
        self.assertGreater(len(game.move_history), 0)
        # Replay every move from scratch: all must be legal.
        replay = Game()
        for san in game.move_history:
            # Re-derive the move by matching SAN against legal moves.
            matched = [m for m in replay.legal_moves()
                       if replay.move_to_san(m) == san]
            self.assertEqual(len(matched), 1, 'SAN %s is ambiguous/illegal' % san)
            replay.make_move(matched[0])
        self.assertEqual(replay.status(), game.status())

    def test_full_game_depth2_is_fast(self):
        start = time.time()
        play_game(depth=2, seed=7)
        self.assertLess(time.time() - start, 120)

    def test_different_seeds_give_different_games(self):
        g1 = play_game(depth=2, seed=1)
        g2 = play_game(depth=2, seed=2)
        self.assertNotEqual(g1.move_history, g2.move_history)


class TestSearchValidationAndReproducibility(unittest.TestCase):
    def test_search_depth_is_bounded(self):
        for depth in (0, -1, 5, True, 1.5):
            with self.subTest(depth=depth):
                with self.assertRaises(ValueError):
                    best_move(Game(), depth=depth)
        with self.assertRaises(ValueError):
            play_game(depth=0)

    def test_checkmate_takes_precedence_over_fifty_move_draw_in_leaf_eval(self):
        from ai import _leaf_eval
        g = Game()
        for uci in ('f2f3', 'e7e5', 'g2g4', 'd8h4'):
            g.make_uci(uci)
        g.halfmove_clock = 100
        self.assertLess(_leaf_eval(g), -90000)

    def test_cli_seed_is_passed_to_ai_rng(self):
        import contextlib
        import io
        from unittest.mock import patch
        from main import play_one_game

        observed = []

        def stop_after_observing_rng(game, depth, rng):
            observed.append(rng.random())
            return None

        for _ in range(2):
            with patch('main.best_move', side_effect=stop_after_observing_rng):
                with contextlib.redirect_stdout(io.StringIO()):
                    play_one_game(depth=1, delay=0, seed=1234, render=False)
        self.assertEqual(observed[0], observed[1])


if __name__ == '__main__':
    unittest.main()
