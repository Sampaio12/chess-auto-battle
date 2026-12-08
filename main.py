#!/usr/bin/env python3
"""Chess Auto Battle — CLI: watch two AIs play a full game of chess.

Usage:
    python main.py                 # one game, depth 2, 0.6s between moves
    python main.py --depth 3       # stronger (slower) play
    python main.py --delay 0       # as fast as possible
    python main.py --games 3       # play three games in a row
    python main.py --seed 42       # reproducible game
    python main.py --quiet         # only the final result, no board
"""

import argparse
import random
import sys
import time

from ai import best_move
from chess import Game


def play_one_game(depth=2, delay=0.6, seed=None, render=True):
    game = Game()
    rng = random.Random(seed) if seed is not None else random
    move_no = 0
    while not game.is_game_over():
        move = best_move(game, depth=depth, rng=rng)
        if move is None:
            break
        san = game.make_move(move)
        move_no += 1
        if render:
            print('\033[H\033[J', end='')  # clear screen
            print('Chess Auto Battle — AI vs AI (depth %d)' % depth)
            print('Move %d: %s' % (move_no, san))
            print()
            print(game.ascii_board())
            print()
            print('Captured by White: %s' % ' '.join(game.captured_pieces()[1]) or '—')
            print('Captured by Black: %s' % ' '.join(game.captured_pieces()[0]) or '—')
            print('Status: %s' % game.status()[0])
            if delay:
                time.sleep(delay)
    state, winner = game.status()
    print()
    print('=' * 40)
    print('Game over after %d moves: %s' % (len(game.move_history), state))
    if winner:
        print('Winner: %s' % ('White' if winner == 'w' else 'Black'))
    print('Result: %s' % game.result_string())
    print('Moves: %s' % ' '.join(game.move_history))
    return game


def main(argv=None):
    parser = argparse.ArgumentParser(description='Chess Auto Battle — AI vs AI')
    parser.add_argument('--depth', type=int, default=2,
                        help='minimax search depth (default 2)')
    parser.add_argument('--delay', type=float, default=0.6,
                        help='seconds between moves (default 0.6)')
    parser.add_argument('--games', type=int, default=1,
                        help='number of games to play (default 1)')
    parser.add_argument('--seed', type=int, default=None,
                        help='random seed for reproducible games')
    parser.add_argument('--quiet', action='store_true',
                        help='print only the final result')
    args = parser.parse_args(argv)

    results = {'w': 0, 'b': 0, None: 0}
    for i in range(args.games):
        seed = None if args.seed is None else args.seed + i
        game = play_one_game(depth=args.depth, delay=args.delay,
                             seed=seed, render=not args.quiet)
        _, winner = game.status()
        results[winner] += 1
        if args.games > 1:
            print('Game %d/%d done.' % (i + 1, args.games))
    if args.games > 1:
        print()
        print('Summary over %d games: White %d — Black %d — Draws %d'
              % (args.games, results['w'], results['b'], results[None]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
