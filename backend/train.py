"""
Training Script
===============
Generates synthetic training data and trains the ChessStyleCNN.

Usage:
    cd backend
    python train.py

The trained model will be saved as chess_style_model.pt and loaded
automatically by the inference module.

For better results, replace the synthetic data with real PGN games
(e.g. from Lichess open database at https://database.lichess.org/).
"""

import random
import sys
import chess
import chess.pgn
import torch
from torch.utils.data import DataLoader, random_split

from ml.model import ChessStyleCNN, ChessDataset, train_model
from utils.board_to_image import board_to_tensor


# ─────────────────────────────────────────────
# Synthetic Dataset Generator
# ─────────────────────────────────────────────
def _style_score(board: chess.Board) -> float:
    """
    Heuristic style score for a position.
    Positive = active / aggressive play; negative = passive / cramped.
    Tuned to loosely match a ~1350 Elo player's tendencies.
    """
    score = 0.0

    # Center control bonus
    center = [chess.E4, chess.E5, chess.D4, chess.D5]
    for sq in center:
        p = board.piece_at(sq)
        if p:
            score += 0.2 if p.color == chess.WHITE else -0.2

    # Piece development bonus (pieces off back rank)
    for pt in [chess.KNIGHT, chess.BISHOP]:
        for sq in board.pieces(pt, chess.WHITE):
            if chess.square_rank(sq) > 0:
                score += 0.1
        for sq in board.pieces(pt, chess.BLACK):
            if chess.square_rank(sq) < 7:
                score -= 0.1

    # Pawn storm penalty (extreme early queen moves)
    wq = board.pieces(chess.QUEEN, chess.WHITE)
    if wq and board.fullmove_number <= 5:
        score -= 0.15 * len(wq)

    return max(-1.0, min(1.0, score))


def generate_synthetic_data(num_games: int = 500) -> tuple[list, list]:
    """Simulate random games and record (tensor, style_score) pairs."""
    tensors, scores = [], []

    for _ in range(num_games):
        board = chess.Board()
        depth = random.randint(8, 40)

        for _ in range(depth):
            if board.is_game_over():
                break
            tensors.append(board_to_tensor(board))
            scores.append(_style_score(board))
            board.push(random.choice(list(board.legal_moves)))

    print(f"[Data] Generated {len(tensors)} positions from {num_games} synthetic games.")
    return tensors, scores


# ─────────────────────────────────────────────
# (Optional) Load from PGN
# ─────────────────────────────────────────────
def load_pgn_data(pgn_path: str, max_games: int = 2000) -> tuple[list, list]:
    """
    Extract positions and labels from a PGN file.
    Label: 1.0 for positions where White wins, -1.0 for Black wins, 0.0 for draw.
    """
    tensors, scores = [], []

    with open(pgn_path) as f:
        game_count = 0
        while game_count < max_games:
            game = chess.pgn.read_game(f)
            if game is None:
                break

            result = game.headers.get("Result", "*")
            label  = 1.0 if result == "1-0" else (-1.0 if result == "0-1" else 0.0)
            if result == "*":
                continue

            board = game.board()
            for move in game.mainline_moves():
                tensors.append(board_to_tensor(board))
                scores.append(label)
                board.push(move)

            game_count += 1

    print(f"[Data] Loaded {len(tensors)} positions from {game_count} PGN games.")
    return tensors, scores


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
if __name__ == "__main__":
    PGN_PATH   = r"C:\Users\shree\Downloads\combined.pgn"        # Set to a .pgn file path to use real data
    NUM_GAMES  = 737
    EPOCHS     = 60
    BATCH      = 64
    SAVE_PATH  = "chess_style_model.pt"

    # ── Build dataset ──
    if PGN_PATH:
        tensors, scores = load_pgn_data(PGN_PATH, max_games=NUM_GAMES)
    else:
        tensors, scores = generate_synthetic_data(num_games=NUM_GAMES)

    dataset = ChessDataset(tensors, scores)
    val_size   = max(1, int(0.1 * len(dataset)))
    train_size = len(dataset) - val_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=BATCH, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(val_ds,   batch_size=BATCH, shuffle=False, num_workers=0)

    print(f"[Train] {train_size} train / {val_size} val samples")

    # ── Train ──
    model = ChessStyleCNN(num_output=1)
    model = train_model(model, train_loader, val_loader, num_epochs=EPOCHS)

    # ── Save ──
    torch.save(model.state_dict(), SAVE_PATH)
    print(f"[Train] Model saved → {SAVE_PATH}")
