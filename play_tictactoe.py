"""Start the game: python play_tictactoe.py   (quit with Ctrl+C)"""
import os
import signal
import time

from TouchAgent import TouchAgent
from TicTacToeAgent import TicTacToeAgent



def main():
    signal.signal(signal.SIGINT, lambda sig, frame: os._exit(0))
    TouchAgent()
    time.sleep(1)
    TicTacToeAgent(skill=1.0)


if __name__ == '__main__':
    main()
