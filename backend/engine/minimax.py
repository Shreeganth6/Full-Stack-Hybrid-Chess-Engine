"""
Minimax Chess Engine
====================
Alpha-beta pruned minimax at depth 3 (~1350 Elo).
Combines classical evaluation with CNN style-score for hybrid move selection.
Includes an opening book and human-like randomness.
"""

import random
import chess
from engine.evaluation import evaluate_board

# ─────────────────────────────────────────────
# Opening Book
# ─────────────────────────────────────────────
# Keys are space-separated SAN move sequences; values are candidate replies.
OPENING_BOOK: dict[str, list[str]] = {
    "": ["e4", "d4"],
    "e4": ["e5"],
    "d4": ["d5"],
    "e4 e5": ["Nf3", "Nc3"],
    "e4 e5 Nf3" : ["Nc6"]
}


def _moves_key(board: chess.Board) -> str:
    """Reconstruct SAN move sequence key from board history."""
    temp = chess.Board()
    parts: list[str] = []
    for move in board.move_stack:
        parts.append(temp.san(move))
        temp.push(move)
    return " ".join(parts)


def get_opening_move(board: chess.Board) -> chess.Move | None:
    """Return a book move if the current position is in the opening table."""
    key = _moves_key(board)
    candidates = OPENING_BOOK.get(key)
    if not candidates:
        return None
    random.shuffle(candidates)            # vary play slightly
    for san in candidates:
        try:
            move = board.parse_san(san)
            if move in board.legal_moves:
                return move
        except Exception:
            continue
    return None


# ─────────────────────────────────────────────
# Move Ordering (improves alpha-beta pruning)
# ─────────────────────────────────────────────
def order_moves(board: chess.Board) -> list[chess.Move]:
    """
    Return legal moves sorted heuristically for better pruning:
    captures > checks > other moves.
    """
    def move_priority(m: chess.Move) -> int:
        score = 0
        if board.is_capture(m):
            # MVV-LVA: value of captured piece
            captured = board.piece_at(m.to_square)
            attacker = board.piece_at(m.from_square)
            if captured and attacker:
                from engine.evaluation import PIECE_VALUES
                score += 10 * PIECE_VALUES.get(captured.piece_type, 0) \
                            - PIECE_VALUES.get(attacker.piece_type, 0)
        board.push(m)
        if board.is_check():
            score += 50
        board.pop()
        if m.promotion:
            score += 900
        return -score   # negative = higher priority

    return sorted(board.legal_moves, key=move_priority)


# ─────────────────────────────────────────────
# Minimax with Alpha-Beta Pruning
# ─────────────────────────────────────────────
def minimax(
    board: chess.Board,
    depth: int,
    alpha: float,
    beta: float,
    maximizing: bool,
) -> float:
    """
    Alpha-beta minimax search.
    Returns centipawn evaluation from White's perspective.
    """
    if depth == 0 or board.is_game_over():
        return evaluate_board(board)

    moves = order_moves(board)

    if maximizing:
        best = float("-inf")
        for move in moves:
            board.push(move)
            val = minimax(board, depth - 1, alpha, beta, False)
            board.pop()
            best = max(best, val)
            alpha = max(alpha, val)
            if beta <= alpha:
                break
        return best
    else:
        best = float("inf")
        for move in moves:
            board.push(move)
            val = minimax(board, depth - 1, alpha, beta, True)
            board.pop()
            best = min(best, val)
            beta = min(beta, val)
            if beta <= alpha:
                break
        return best


# ─────────────────────────────────────────────
# Hybrid Scoring
# ─────────────────────────────────────────────
def hybrid_score(
    minimax_val: float,
    cnn_score: float,
    w_minimax: float = 1.0,
    w_cnn: float = 150.0,
) -> float:
    """Combine minimax and CNN style scores."""
    return w_minimax * minimax_val + w_cnn * cnn_score


# ─────────────────────────────────────────────
# Main Entry Point
# ─────────────────────────────────────────────
def get_best_move(
    board: chess.Board,
    ml_engine=None,
    depth: int = 3,
    randomness: float = 0.01,
) -> tuple[chess.Move, str]:
    """
    Determine the best move using the hybrid engine.

    1. Check opening book first.
    2. Run minimax on all legal moves.
    3. Score each resulting position with CNN (if model loaded).
    4. Combine scores 70/30.
    5. Add ~0.01% randomness to simulate human play (~1350 level).

    Returns:
        (best_move: chess.Move, reason: str)
    """
    # ── Opening book ──
    book_move = get_opening_move(board)
    if book_move:
        reason = _generate_reason(board, book_move, from_book=True)
        return book_move, reason

    is_white = board.turn == chess.WHITE
    move_scores: list[tuple[chess.Move, float]] = []

    for move in board.legal_moves:
        board.push(move)

        mm_val = minimax(
            board, depth - 1,
            float("-inf"), float("inf"),
            not is_white,
        )
        # Flip sign so higher = better for current player
        mm_val = mm_val if is_white else -mm_val

        cnn_val = 0.0
        if ml_engine is not None:
            try:
                cnn_val = ml_engine.score_position(board)
                if not is_white:
                    cnn_val = -cnn_val
            except Exception:
                cnn_val = 0.0

        score = hybrid_score(mm_val, cnn_val)
        move_scores.append((move, score))
        board.pop()

    # Sort descending (higher = better for current player)
    move_scores.sort(key=lambda x: x[1], reverse=True)

    # ── Human-like randomness: occasionally pick 2nd or 3rd best ──
    if random.random() < randomness and len(move_scores) > 2:
        pool_size = max(2, len(move_scores) // 6)
        chosen_move, _ = random.choice(move_scores[1:3])
        reason = _generate_reason(board, chosen_move, creative=True)
    else:
        chosen_move, _ = move_scores[0]
        reason = _generate_reason(board, chosen_move)

    return chosen_move, reason


# ─────────────────────────────────────────────
# Reason Generation
# ─────────────────────────────────────────────
def _generate_reason(
    board: chess.Board,
    move: chess.Move,
    from_book: bool = False,
    creative: bool = False,
) -> str:
    """Generate a human-readable explanation for the chosen move."""
    if from_book:
        piece = board.piece_at(move.from_square)
        name = chess.piece_name(piece.piece_type).capitalize() if piece else "Piece"
        return f"Following opening theory — {name} development."

    if creative:
        return "Exploring a creative alternative rather than the most principled line."

    reasons: list[str] = []
    piece = board.piece_at(move.from_square)
    piece_name = chess.piece_name(piece.piece_type).capitalize() if piece else "Piece"
    dest = chess.square_name(move.to_square)

    # Tactical reasons
    if board.is_capture(move):
        captured = board.piece_at(move.to_square)
        cap_name = chess.piece_name(captured.piece_type).capitalize() if captured else "piece"
        reasons.append(f"captures the {cap_name} on {dest}")

    board.push(move)
    if board.is_checkmate():
        reasons.insert(0, "delivers checkmate!")
    elif board.is_check():
        reasons.append("gives check, forcing a response")
    board.pop()

    if move.promotion:
        reasons.append("promotes the pawn")

    # Strategic reasons
    if not reasons:
        if piece and piece.piece_type == chess.KNIGHT:
            reasons.append(f"develops knight to {dest}, controlling key squares")
        elif piece and piece.piece_type == chess.BISHOP:
            reasons.append(f"develops bishop to {dest}, opening diagonal pressure")
        elif piece and piece.piece_type == chess.PAWN:
            center = {chess.E4, chess.E5, chess.D4, chess.D5}
            if move.to_square in center:
                reasons.append(f"advances pawn to {dest}, seizing center control")
            else:
                reasons.append(f"pawn advances to {dest}")
        elif piece and piece.piece_type == chess.QUEEN:
            reasons.append(f"activates queen to {dest}")
        elif piece and piece.piece_type == chess.ROOK:
            reasons.append(f"rook to {dest}, targeting open file")
        elif piece and piece.piece_type == chess.KING:
            reasons.append(f"king moves to {dest} for safety")
        else:
            reasons.append(f"best available move in this position")

    return f"{piece_name} — " + ", ".join(reasons) + "."
