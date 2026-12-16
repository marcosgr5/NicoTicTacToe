"""Tests that need neither the robot nor the touchscreen: python -m unittest"""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tictactoe as ttt
from sign_recognition import recognize_mark


class RulesTest(unittest.TestCase):

    def test_winner(self):
        board = list('XXXOO    ')
        self.assertEqual(ttt.winner(board), ('X', (0, 1, 2)))
        self.assertEqual(ttt.winner(list('XOXXOOOXX')), (ttt.DRAW, None))
        self.assertEqual(ttt.winner(ttt.empty_board()), (None, None))

    def test_takes_win_and_blocks(self):
        self.assertEqual(ttt.choose_move(list('OO XX    '), 'O'), 2)   # win
        self.assertEqual(ttt.choose_move(list('XX  O    '), 'O'), 2)   # block

    def test_perfect_play_never_loses(self):
        rng = random.Random(0)
        for _ in range(30):
            board, turn = ttt.empty_board(), 'X'   # random human starts
            while ttt.winner(board)[0] is None:
                if turn == 'X':
                    cell = rng.choice(ttt.legal_moves(board))
                else:
                    cell = ttt.choose_move(board, 'O', 1.0, rng)
                board[cell] = turn
                turn = ttt.other(turn)
            self.assertNotEqual(ttt.winner(board)[0], 'X')


class GeometryTest(unittest.TestCase):

    def test_cell_center_roundtrip(self):
        for cell in range(9):
            self.assertEqual(ttt.cell_at(*ttt.cell_center(cell)), cell)
        self.assertIsNone(ttt.cell_at(0, 0))

    def test_robot_flip_is_involution(self):
        point = (123.0, 456.0)
        self.assertEqual(ttt.to_robot(ttt.to_robot(point)), point)


class RecognitionTest(unittest.TestCase):

    def test_cross(self):
        self.assertEqual(recognize_mark(ttt.cross_trajectories(4))[0], 'X')

    def test_plus(self):
        cx, cy = ttt.cell_center(4)
        plus = [[(cx - 90, cy), (cx + 90, cy)], [(cx, cy - 90), (cx, cy + 90)]]
        self.assertEqual(recognize_mark(plus)[0], 'X')

    def test_circle(self):
        self.assertEqual(recognize_mark([ttt.circle_trajectory(4)])[0], 'O')

    def test_empty(self):
        self.assertEqual(recognize_mark([])[0], None)


if __name__ == '__main__':
    unittest.main()
