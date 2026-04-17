"""
Board → Image / Tensor Utilities
=================================
Converts a python-chess Board object into:
    • A 12-channel PyTorch tensor for CNN input
    • A PIL Image for visualization / dataset creation
    • A raw numpy array
"""

import chess
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont


# ─────────────────────────────────────────────
# Piece → Channel Mapping
# ─────────────────────────────────────────────
# 12 channels: 6 piece types × 2 colors
# Channels 0-5: White  (P=0, N=1, B=2, R=3, Q=4, K=5)
# Channels 6-11: Black  (p=6, n=7, b=8, r=9, q=10, k=11)
_PIECE_CHANNEL: dict[tuple[chess.PieceType, chess.Color], int] = {
    (chess.PAWN,   chess.WHITE): 0,
    (chess.KNIGHT, chess.WHITE): 1,
    (chess.BISHOP, chess.WHITE): 2,
    (chess.ROOK,   chess.WHITE): 3,
    (chess.QUEEN,  chess.WHITE): 4,
    (chess.KING,   chess.WHITE): 5,
    (chess.PAWN,   chess.BLACK): 6,
    (chess.KNIGHT, chess.BLACK): 7,
    (chess.BISHOP, chess.BLACK): 8,
    (chess.ROOK,   chess.BLACK): 9,
    (chess.QUEEN,  chess.BLACK): 10,
    (chess.KING,   chess.BLACK): 11,
}

# Unicode symbols for image rendering
_PIECE_UNICODE: dict[tuple[chess.PieceType, chess.Color], str] = {
    (chess.PAWN,   chess.WHITE): "♙",
    (chess.KNIGHT, chess.WHITE): "♘",
    (chess.BISHOP, chess.WHITE): "♗",
    (chess.ROOK,   chess.WHITE): "♖",
    (chess.QUEEN,  chess.WHITE): "♕",
    (chess.KING,   chess.WHITE): "♔",
    (chess.PAWN,   chess.BLACK): "♟",
    (chess.KNIGHT, chess.BLACK): "♞",
    (chess.BISHOP, chess.BLACK): "♝",
    (chess.ROOK,   chess.BLACK): "♜",
    (chess.QUEEN,  chess.BLACK): "♛",
    (chess.KING,   chess.BLACK): "♚",
}

_LIGHT_SQ = (240, 217, 181)
_DARK_SQ  = (181, 136,  99)
_LAST_LIGHT = (205, 210, 106)
_LAST_DARK  = (170, 162,  58)


# ─────────────────────────────────────────────
# Tensor Conversion
# ─────────────────────────────────────────────
def board_to_tensor(board: chess.Board) -> torch.Tensor:
    """
    Convert board to a (12, 8, 8) float32 tensor.

    Coordinate convention:
        tensor[channel][0][file] = rank 8 (top of board for White)
        tensor[channel][7][file] = rank 1 (bottom of board for White)
    """
    planes = np.zeros((12, 8, 8), dtype=np.float32)
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece is not None:
            ch = _PIECE_CHANNEL[(piece.piece_type, piece.color)]
            rank = chess.square_rank(sq)   # 0 = rank 1, 7 = rank 8
            file = chess.square_file(sq)
            planes[ch][7 - rank][file] = 1.0
    return torch.from_numpy(planes)


# ─────────────────────────────────────────────
# Image Rendering
# ─────────────────────────────────────────────
def board_to_image(
    board: chess.Board,
    size: int = 400,
    last_move: chess.Move | None = None,
    highlight_squares: list[chess.Square] | None = None,
) -> Image.Image:
    """
    Render the board as a PIL RGB Image.

    Args:
        board:             chess.Board to render
        size:              Width & height in pixels (must be divisible by 8)
        last_move:         Highlight the from/to squares of this move
        highlight_squares: Additional squares to highlight (e.g. hints)

    Returns:
        PIL.Image.Image  (RGB)
    """
    cell = size // 8
    img  = Image.new("RGB", (size, size), color=_LIGHT_SQ)
    draw = ImageDraw.Draw(img)

    last_sqs  = {last_move.from_square, last_move.to_square} if last_move else set()
    hint_sqs  = set(highlight_squares) if highlight_squares else set()

    # Try to load a font; fall back to PIL default
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", cell - 8)
    except OSError:
        font = ImageFont.load_default()

    for rank in range(7, -1, -1):          # rank 8 → 1 (top → bottom)
        for file in range(8):
            sq = chess.square(file, rank)
            x  = file * cell
            y  = (7 - rank) * cell

            is_light = (rank + file) % 2 == 1
            if sq in hint_sqs:
                bg = (246, 246, 105)
            elif sq in last_sqs:
                bg = _LAST_LIGHT if is_light else _LAST_DARK
            else:
                bg = _LIGHT_SQ if is_light else _DARK_SQ

            draw.rectangle([x, y, x + cell - 1, y + cell - 1], fill=bg)

            piece = board.piece_at(sq)
            if piece is not None:
                symbol = _PIECE_UNICODE[(piece.piece_type, piece.color)]
                piece_color = (255, 255, 255) if piece.color == chess.WHITE else (30, 30, 30)
                draw.text((x + 4, y + 2), symbol, font=font, fill=piece_color)

    return img


def board_to_image_array(board: chess.Board, **kwargs) -> np.ndarray:
    """Return the board image as a numpy uint8 array of shape (H, W, 3)."""
    return np.array(board_to_image(board, **kwargs))
