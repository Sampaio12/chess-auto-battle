#!/usr/bin/env python3
"""Chess Auto Battle — optional tkinter GUI.

Watch the two AIs play on a graphical board with play/pause,
a speed slider and step-by-step mode.

Usage:
    python gui.py [--depth 2]
"""

import argparse
import tkinter as tk
from tkinter import ttk

from ai import best_move
from chess import Game

LIGHT = '#f0d9b5'
DARK = '#b58863'
WHITE_GLYPH = {'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙'}
BLACK_GLYPH = {'K': '♚', 'Q': '♛', 'R': '♜', 'B': '♝', 'N': '♞', 'P': '♟'}


class ChessGUI:
    def __init__(self, root, depth=2):
        self.root = root
        self.depth = depth
        self.game = Game()
        self.playing = False
        self.delay_ms = 600
        self.last_move = None

        root.title('Chess Auto Battle — AI vs AI')
        self.canvas = tk.Canvas(root, width=480, height=480)
        self.canvas.pack(padx=10, pady=10)
        self.canvas.bind('<Button-1>', self._on_click)

        controls = ttk.Frame(root)
        controls.pack(pady=5)
        self.play_btn = ttk.Button(controls, text='▶ Play', command=self.toggle_play)
        self.play_btn.pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text='Step', command=self.step).pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text='Restart', command=self.restart).pack(side=tk.LEFT, padx=4)
        ttk.Label(controls, text='Speed:').pack(side=tk.LEFT, padx=(12, 2))
        self.speed = ttk.Scale(controls, from_=100, to=2000, orient=tk.HORIZONTAL,
                               length=150, command=self._on_speed)
        self.speed.set(self.delay_ms)
        self.speed.pack(side=tk.LEFT, padx=4)

        self.status = ttk.Label(root, text='White to move', font=('TkDefaultFont', 11))
        self.status.pack(pady=4)
        self.history = tk.Text(root, height=6, width=60, state=tk.DISABLED)
        self.history.pack(padx=10, pady=(0, 10))

        self.selected = None
        self._draw()

    def _on_speed(self, value):
        self.delay_ms = int(float(value))

    def _draw(self):
        self.canvas.delete('all')
        size = 60
        for r in range(8):
            for c in range(8):
                x0, y0 = c * size, r * size
                color = LIGHT if (r + c) % 2 == 0 else DARK
                if self.last_move and (r, c) in self.last_move:
                    color = '#f7e26b' if color == LIGHT else '#d9b64a'
                self.canvas.create_rectangle(x0, y0, x0 + size, y0 + size,
                                             fill=color, outline='')
                piece = self.game.board[r][c]
                if piece:
                    glyph = (WHITE_GLYPH if piece.isupper() else BLACK_GLYPH)[piece.upper()]
                    fill = 'white' if piece.isupper() else 'black'
                    self.canvas.create_text(x0 + size // 2, y0 + size // 2,
                                            text=glyph, font=('DejaVu Sans', 34),
                                            fill=fill)
                if c == 0:
                    self.canvas.create_text(x0 + 6, y0 + 8, text=str(8 - r),
                                            font=('TkDefaultFont', 9), anchor=tk.NW,
                                            fill='#555555')
                if r == 7:
                    self.canvas.create_text(x0 + size - 6, y0 + size - 8,
                                            text=chr(ord('a') + c),
                                            font=('TkDefaultFont', 9), anchor=tk.SE,
                                            fill='#555555')
        state, winner = self.game.status()
        if state == 'checkmate':
            text = 'Checkmate! %s wins.' % ('White' if winner == 'w' else 'Black')
        elif state == 'stalemate':
            text = 'Stalemate — draw.'
        elif state.startswith('draw'):
            text = 'Draw (%s).' % state
        else:
            text = '%s to move — move %d' % (
                'White' if self.game.turn == 'w' else 'Black',
                len(self.game.move_history) + 1)
        self.status.config(text=text)
        self.history.config(state=tk.NORMAL)
        self.history.delete('1.0', tk.END)
        self.history.insert(tk.END, ' '.join(self.game.move_history))
        self.history.config(state=tk.DISABLED)

    def _on_click(self, event):
        # Clicking a square shows its legal moves as dots (watch-only board).
        col, row = event.x // 60, event.y // 60
        if not (0 <= row < 8 and 0 <= col < 8):
            return
        self.selected = (row, col)
        self._draw()
        for move in self.game.legal_moves():
            if (move[0], move[1]) == (row, col):
                x = move[3] * 60 + 30
                y = move[2] * 60 + 30
                self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8,
                                        fill='#3a7d44', outline='')

    def step(self):
        if self.game.is_game_over():
            self.playing = False
            self.play_btn.config(text='▶ Play')
            return
        move = best_move(self.game, depth=self.depth)
        if move is None:
            return
        self.game.make_move(move)
        self.last_move = [(move[0], move[1]), (move[2], move[3])]
        self._draw()

    def toggle_play(self):
        if self.game.is_game_over():
            return
        self.playing = not self.playing
        self.play_btn.config(text='⏸ Pause' if self.playing else '▶ Play')
        if self.playing:
            self._tick()

    def _tick(self):
        if not self.playing:
            return
        if self.game.is_game_over():
            self.playing = False
            self.play_btn.config(text='▶ Play')
            return
        self.step()
        self.root.after(self.delay_ms, self._tick)

    def restart(self):
        self.game = Game()
        self.last_move = None
        self.playing = False
        self.play_btn.config(text='▶ Play')
        self._draw()


def main():
    parser = argparse.ArgumentParser(description='Chess Auto Battle GUI')
    parser.add_argument('--depth', type=int, default=2)
    args = parser.parse_args()
    root = tk.Tk()
    ChessGUI(root, depth=args.depth)
    root.mainloop()


if __name__ == '__main__':
    main()
