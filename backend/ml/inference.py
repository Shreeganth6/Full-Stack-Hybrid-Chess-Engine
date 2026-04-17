"""
ML Inference
============
Loads the trained ChessStyleCNN and provides position/move scoring.
Falls back gracefully if no model weights are found (returns 0.0).
"""

import numpy as np
import torch
import chess

from ml.model import ChessStyleCNN
from utils.board_to_image import board_to_tensor


class ChessMLInference:
    """
    Wrapper around ChessStyleCNN for inference.

    Usage:
        engine = ChessMLInference("chess_style_model.pt")
        score  = engine.score_position(board)          # float in [-1, 1]
        move_s = engine.score_move(board, move)        # float in [-1, 1]
    """

    def __init__(self, model_path: str | None = None) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model  = ChessStyleCNN(num_output=1)
        self._loaded = False

        if model_path:
            try:
                state = torch.load(model_path, map_location=self.device, weights_only=True)
                self.model.load_state_dict(state)
                self._loaded = True
                print(f"[ML] Model loaded from '{model_path}'")
            except FileNotFoundError:
                print(f"[ML] '{model_path}' not found — running with untrained weights (neutral scoring).")
            except Exception as e:
                print(f"[ML] Failed to load model: {e} — falling back to neutral scoring.")

        self.model.to(self.device)
        self.model.eval()

    # ──────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────

    def score_position(self, board: chess.Board) -> float:
        """
        Score the current board position.

        Returns:
            float in [-1, 1]: positive = favours White's style, negative = Black's.
        """
        if not self._loaded:
            return 0.0   # neutral when no model is loaded

        tensor = board_to_tensor(board).unsqueeze(0).to(self.device)
        with torch.no_grad():
            raw = self.model(tensor).item()
        return float(np.tanh(raw))   # squash to [-1, 1]

    def score_move(self, board: chess.Board, move: chess.Move) -> float:
        """
        Score the position that *results* from applying a given move.

        Returns:
            float in [-1, 1]
        """
        board.push(move)
        score = self.score_position(board)
        board.pop()
        return score

    def rank_moves(
        self,
        board: chess.Board,
        moves: list[chess.Move],
    ) -> list[tuple[chess.Move, float]]:
        """
        Return (move, cnn_score) pairs sorted best-first for the side to move.
        White maximises; Black minimises.
        """
        scored = [(m, self.score_move(board, m)) for m in moves]
        reverse = board.turn == chess.WHITE
        return sorted(scored, key=lambda x: x[1], reverse=reverse)
