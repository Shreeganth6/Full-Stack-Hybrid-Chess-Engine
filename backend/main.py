"""
Chess Bot Backend - FastAPI Application
========================================
Main entry point for the chess bot API.
Handles move parsing, board management, and hybrid engine responses.
"""

import random
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import chess

from engine.minimax import get_best_move
from ml.inference import ChessMLInference

# ─────────────────────────────────────────────
# App Setup
# ─────────────────────────────────────────────
app = FastAPI(
    title="Chess Bot API",
    description="Hybrid Minimax + CNN Chess Engine (~1350 Elo)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ml_engine = ChessMLInference(model_path="chess_style_model.pt")


# ─────────────────────────────────────────────
# Schemas
# ─────────────────────────────────────────────
class MoveRequest(BaseModel):
    moves: str = ""           # e.g. "e4 e5 Nf3 Nc6"
    fen: Optional[str] = None # Alternatively supply a FEN directly

class MoveResponse(BaseModel):
    best_move: str
    fen: str
    board_ascii: str
    reason: str
    legal_moves: list[str]
    is_check: bool
    is_checkmate: bool
    is_stalemate: bool
    turn: str                 # "white" or "black"
    move_number: int


# ─────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────
@app.get("/health")
async def health_check():
    """Health probe for container orchestrators."""
    return {"status": "ok", "engine": "minimax+cnn", "elo": "~1350"}


@app.post("/next-move", response_model=MoveResponse)
async def next_move(request: MoveRequest):
    """
    Given move annotations (SAN) or a FEN, return the engine's best move.

    Example request:
        POST /next-move
        { "moves": "e4 e5 Nf3 Nc6" }

    Example response:
        {
          "best_move": "Bc4",
          "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
          "board_ascii": "...",
          "reason": "Developing bishop toward f7, preparing Italian Game",
          ...
        }
    """
    board = chess.Board()

    # ── Build board from supplied FEN or move list ──
    if request.fen:
        try:
            board = chess.Board(request.fen)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid FEN: {e}")
    elif request.moves.strip():
        move_tokens = request.moves.strip().split()
        for token in move_tokens:
            try:
                move = board.parse_san(token)
                board.push(move)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid or illegal move: '{token}' in position {board.fen()}"
                )

    # Guard: game already over?
    if board.is_game_over():
        outcome = board.outcome()
        raise HTTPException(
            status_code=422,
            detail=f"Game is already over: {outcome.result() if outcome else 'unknown'}"
        )

    # ── Get best move from hybrid engine ──
    best_move_obj, reason = get_best_move(board, ml_engine=ml_engine, depth=3)

    # Apply the move so we can return the resulting FEN
    san_move = board.san(best_move_obj)
    board.push(best_move_obj)

    return MoveResponse(
        best_move=san_move,
        fen=board.fen(),
        board_ascii=str(board),
        reason=reason,
        legal_moves=[board.san(m) for m in board.legal_moves],
        is_check=board.is_check(),
        is_checkmate=board.is_checkmate(),
        is_stalemate=board.is_stalemate(),
        turn="white" if board.turn == chess.WHITE else "black",
        move_number=board.fullmove_number,
    )


@app.post("/validate-move")
async def validate_move(request: dict):
    """
    Validate whether a given move is legal in the current position.
    Body: { "fen": "...", "move": "e4" }
    """
    fen = request.get("fen", chess.STARTING_FEN)
    move_san = request.get("move", "")
    try:
        board = chess.Board(fen)
        move = board.parse_san(move_san)
        legal = move in board.legal_moves
        board.push(move)
        return {"legal": legal, "new_fen": board.fen() if legal else None}
    except Exception as e:
        return {"legal": False, "error": str(e)}


@app.get("/opening-book")
async def get_opening_book():
    """Return the engine's hardcoded opening repertoire."""
    from engine.minimax import OPENING_BOOK
    return {"openings": OPENING_BOOK}
