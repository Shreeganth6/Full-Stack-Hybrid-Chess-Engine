# ♟ Chess Bot — Hybrid Minimax + CNN (~1350 Elo)

A full-stack chess engine combining classical **Minimax with alpha-beta pruning** and a **CNN style-scoring model**. Comes with a React frontend for interactive play.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  React Frontend (Vite)                                  │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │ Chess    │  │ Move Input   │  │ Engine Panel       │ │
│  │ Board    │  │ & History    │  │ + Explanation      │ │
│  └────┬─────┘  └──────┬───────┘  └──────────┬─────────┘ │
└───────┼───────────────┼─────────────────────┼───────────┘
        │ POST /next-move (SAN moves or FEN)   │
┌───────▼───────────────────────────────────────────────┐
│  FastAPI Backend                                      │
│  ┌─────────────┐   ┌──────────────┐                  │
│  │  Minimax    │   │  CNN Scorer  │  (optional .pt)  │
│  │  Depth 3    │   │  Style Score │                  │
│  └──────┬──────┘   └──────┬───────┘                  │
│         │  final = 0.7×mm + 0.3×cnn                  │
│         └──────────────┬──────────────────────────────│
│                  Best Move + FEN + Reason             │
└───────────────────────────────────────────────────────┘
```

---

## Quick Start

### 1 — Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The API will be live at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

**Optional — train the CNN:**
```bash
python train.py          # generates synthetic data and saves chess_style_model.pt
```
Point `model_path` in `main.py` to the saved `.pt` file to enable ML scoring.

---

### 2 — Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## API Reference

### `POST /next-move`

Request:
```json
{ "moves": "e4 e5 Nf3 Nc6" }
```

Response:
```json
{
  "best_move": "Bc4",
  "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
  "board_ascii": "r . b q k b n r\np p p p . p p p\n. . n . . . . .\n. . . . p . . .\n. . B . P . . .\n. . . . . N . .\nP P P P . P P P\nR N B Q K . . R",
  "reason": "Bishop — develops bishop to c4, opening diagonal pressure.",
  "legal_moves": ["d5", "Nf6", "a6", "..."],
  "is_check": false,
  "is_checkmate": false,
  "is_stalemate": false,
  "turn": "black",
  "move_number": 3
}
```

### `POST /validate-move`

Request:
```json
{ "fen": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1", "move": "e5" }
```

### `GET /health`

Returns engine status and Elo setting.

---

## Project Structure

```
backend/
├── main.py               FastAPI app, routes, CORS
├── requirements.txt
├── train.py              CNN training script
├── chess_style_model.pt  (generated after training)
├── engine/
│   ├── minimax.py        Alpha-beta minimax + opening book + hybrid scorer
│   └── evaluation.py     Material, PST, mobility, pawn-structure evaluation
├── ml/
│   ├── model.py          ChessStyleCNN (ResNet-style), dataset, training loop
│   └── inference.py      InferenceWrapper — score_position / score_move
└── utils/
    └── board_to_image.py board_to_tensor (12ch), board_to_image (PIL), array

frontend/
├── src/
│   ├── App.jsx
│   ├── components/
│   │   ├── ChessBoard.jsx
│   │   ├── EnginePanel.jsx
│   │   └── MoveHistory.jsx
│   └── api/
│       └── chessApi.js   Axios wrapper for /next-move
└── package.json
```

---

## Elo Tuning

| Parameter         | Current | Effect                        |
|-------------------|---------|-------------------------------|
| Minimax depth     | 3       | Higher = stronger (slower)    |
| Randomness        | 12 %    | Higher = more human-like      |
| Opening book size | ~20     | Larger = better openings      |
| CNN weight        | 0.30    | Higher = more style influence |

---

## Tech Stack

- **Python**: FastAPI, python-chess, PyTorch, Pillow
- **Frontend**: React + Vite, react-chessboard (optional), Tailwind CSS
- **ML**: Residual CNN, AdamW, Cosine LR schedule, Huber loss
