"""
Board Evaluation
================
Static evaluation function for the minimax engine.
Uses material counting + piece-square tables + mobility bonus.
Tuned to approximately 1350 Elo strength.
"""

import chess

# ─────────────────────────────────────────────
# Material Values (centipawns)
# ─────────────────────────────────────────────
PIECE_VALUES: dict[chess.PieceType, int] = {
    chess.PAWN:   100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK:   500,
    chess.QUEEN:  900,
    chess.KING:   20_000,
}

# ─────────────────────────────────────────────
# Piece-Square Tables (from White's POV, rank 8 → rank 1)
# Higher values = preferred squares for that piece type.
# ─────────────────────────────────────────────

PAWN_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 27, 27, 10,  5,  5,
     0,  0,  0, 25, 25,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0,
]

KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

ROOK_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  0,  5,  5,  0,  0,  0,
]

QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  5,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]

KING_MIDDLE_PST = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20,
]

KING_ENDGAME_PST = [
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50,
]

PST_MAP: dict[chess.PieceType, list[int]] = {
    chess.PAWN:   PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK:   ROOK_PST,
    chess.QUEEN:  QUEEN_PST,
    chess.KING:   KING_MIDDLE_PST,
}


def _is_endgame(board: chess.Board) -> bool:
    """Detect endgame: both sides have no queens or very little material."""
    queens = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))
    minor_pieces = (
        len(board.pieces(chess.ROOK, chess.WHITE))  + len(board.pieces(chess.ROOK, chess.BLACK))
        + len(board.pieces(chess.BISHOP, chess.WHITE)) + len(board.pieces(chess.BISHOP, chess.BLACK))
        + len(board.pieces(chess.KNIGHT, chess.WHITE)) + len(board.pieces(chess.KNIGHT, chess.BLACK))
    )
    return queens == 0 or (queens <= 2 and minor_pieces <= 2)


def _pst_index(square: chess.Square, color: chess.Color) -> int:
    """Map a square to its piece-square table index for a given color."""
    rank = chess.square_rank(square)
    file = chess.square_file(square)
    if color == chess.WHITE:
        return (7 - rank) * 8 + file   # PST is from White's top-to-bottom perspective
    else:
        return rank * 8 + file


def _piece_value(board: chess.Board, square: chess.Square, endgame: bool) -> int:
    """Return the net value (material + positional) for the piece on the given square."""
    piece = board.piece_at(square)
    if piece is None:
        return 0

    material = PIECE_VALUES[piece.piece_type]

    if piece.piece_type == chess.KING and endgame:
        table = KING_ENDGAME_PST
    else:
        table = PST_MAP[piece.piece_type]

    positional = table[_pst_index(square, piece.color)]

    return (material + positional) if piece.color == chess.WHITE else -(material + positional)


def evaluate_board(board: chess.Board) -> float:
    """
    Static evaluation function.
    Returns a centipawn score: positive = White is better, negative = Black.

    Components:
        1. Terminal state checks (checkmate / draw)
        2. Material + piece-square tables
        3. Mobility bonus
        4. Bishop pair bonus
        5. Doubled / isolated pawn penalty
    """
    # ── Terminal states ──
    if board.is_checkmate():
        # The side that just moved delivered checkmate
        return -99_999 if board.turn == chess.WHITE else 99_999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_draw():
        return 0

    endgame = _is_endgame(board)
    score = 0.0

    # ── 1. Material + PST ──
    for sq in chess.SQUARES:
        score += _piece_value(board, sq, endgame)

    # ── 2. Mobility ──
    # Save turn, then count moves for each side
    saved_turn = board.turn
    board.turn = chess.WHITE
    white_mob = board.legal_moves.count()
    board.turn = chess.BLACK
    black_mob = board.legal_moves.count()
    board.turn = saved_turn
    score += 5 * (white_mob - black_mob)

    # ── 3. Bishop pair bonus ──
    if len(board.pieces(chess.BISHOP, chess.WHITE)) >= 2:
        score += 30
    if len(board.pieces(chess.BISHOP, chess.BLACK)) >= 2:
        score -= 30

    # ── 4. Pawn structure penalties ──
    score += _pawn_structure_penalty(board, chess.WHITE)
    score -= _pawn_structure_penalty(board, chess.BLACK)

    # ── 5. Early Queen Penalty (discourage unprincipled attacks) ──
    if board.fullmove_number <= 5:
        wq = board.pieces(chess.QUEEN, chess.WHITE)
        bq = board.pieces(chess.QUEEN, chess.BLACK)
        if wq:
            sq = list(wq)[0]
            if chess.square_rank(sq) > 0:  # Queen moved from 1st rank
                score -= 150
        if bq:
            sq = list(bq)[0]
            if chess.square_rank(sq) < 7:  # Queen moved from 8th rank
                score += 150

    return score


def _pawn_structure_penalty(board: chess.Board, color: chess.Color) -> float:
    """Return a negative penalty for doubled/isolated pawns (from White's perspective)."""
    pawns = board.pieces(chess.PAWN, color)
    file_counts = [0] * 8

    for sq in pawns:
        file_counts[chess.square_file(sq)] += 1

    penalty = 0.0
    for f, count in enumerate(file_counts):
        if count == 0:
            continue
        # Doubled pawns
        if count > 1:
            penalty -= 15 * (count - 1)
        # Isolated pawns
        left  = file_counts[f - 1] if f > 0 else 0
        right = file_counts[f + 1] if f < 7 else 0
        if left == 0 and right == 0:
            penalty -= 10

    return penalty
