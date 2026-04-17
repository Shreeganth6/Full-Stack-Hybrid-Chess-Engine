# ♟ Chess Bot — Full Stack (~1350 Elo)

> **Hybrid Minimax + CNN** chess engine with a React frontend.

---

## ⚡ Quick Start (3 commands)

```bash
# 1. Backend
cd backend && pip install -r requirements.txt && uvicorn main:app --reload --port 8000

# 2. Frontend (new terminal)
cd frontend && npm install && npm run dev

# 3. Open
open http://localhost:5173
```

---

## 🏗️ Architecture

```
chess_bot/
├── backend/                     Python / FastAPI
│   ├── main.py                  ← API routes (CORS, Pydantic)
│   ├── requirements.txt
│   ├── train.py                 ← Train the CNN
│   ├── chess_style_model.pt     ← (generated after training)
│   ├── engine/
│   │   ├── minimax.py           ← Alpha-beta minimax, opening book, hybrid scorer
│   │   └── evaluation.py        ← Material + PST + mobility + pawn-structure
│   ├── ml/
│   │   ├── model.py             ← ChessStyleCNN (ResNet), Dataset, train_model()
│   │   └── inference.py         ← ChessMLInference wrapper
│   └── utils/
│       └── board_to_image.py    ← board_to_tensor / board_to_image (PIL)
│
└── frontend/                    React + Vite
    ├── src/
    │   ├── App.jsx              ← Root layout
    │   ├── index.css            ← Global design system
    │   ├── main.jsx
    │   ├── api/
    │   │   └── chessApi.js      ← Axios wrapper (fetchNextMove, validateMove …)
    │   ├── hooks/
    │   │   └── useChessGame.js  ← All game state + API calls
    │   └── components/
    │       ├── ChessBoard.jsx   ← react-chessboard + highlight squares
    │       ├── EnginePanel.jsx  ← Move badge + reasoning text
    │       ├── MoveHistory.jsx  ← Scrollable SAN move list
    │       ├── ControlPanel.jsx ← Input, PGN loader, action buttons
    │       └── StatusBar.jsx    ← Turn, move number, check indicator
    ├── vite.config.js           ← Dev proxy → port 8000
    └── package.json
```

---

## 🌐 API Reference

### `POST /next-move`

```json
// Request
{ "moves": "e4 e5 Nf3 Nc6" }

// — OR —
{ "fen": "rnbqkb1r/pppp1ppp/4pn2/8/2PPP3/8/PP3PPP/RNBQKBNR w KQkq - 0 4" }
```

```json
// Response
{
  "best_move":    "Bc4",
  "fen":          "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
  "board_ascii":  "r . b q k b n r\np p p p . p p p\n...",
  "reason":       "Bishop — develops bishop to c4, opening diagonal pressure.",
  "legal_moves":  ["d5", "Nf6", "a6", "b5"],
  "is_check":     false,
  "is_checkmate": false,
  "is_stalemate": false,
  "turn":         "black",
  "move_number":  3
}
```

### `POST /validate-move`

```json
// Request
{ "fen": "...", "move": "e4" }

// Response
{ "legal": true, "new_fen": "..." }
```

### `GET /health`

```json
{ "status": "ok", "engine": "minimax+cnn", "elo": "~1350" }
```

### `GET /opening-book`

Returns the full opening repertoire dictionary.

---

## 🤖 ML Model

### What it does
The **ChessStyleCNN** takes the board as a **12-channel 8×8 tensor** (one channel per piece type × color) and outputs a scalar style score. This is blended with the minimax score:

```
final_score = 0.7 × minimax_score + 0.3 × cnn_score
```

### Train it yourself

```bash
cd backend
python train.py            # generates chess_style_model.pt
```

By default, training uses **synthetic random games**. For stronger style matching, point it at a real PGN file (e.g. from [Lichess Open Database](https://database.lichess.org)):

```python
# In train.py, set:
PGN_PATH = "path/to/your_games.pgn"
NUM_GAMES = 5000
```

Then enable the trained model in `main.py`:

```python
ml_engine = ChessMLInference(model_path="chess_style_model.pt")
```

---

## 🎯 Elo Calibration

| Setting            | Value | Adjustment                        |
|--------------------|-------|-----------------------------------|
| Minimax depth      | 3     | ↑ depth = stronger (& slower)     |
| Randomness         | 12%   | ↑ = more human-like mistakes      |
| CNN weight         | 0.30  | ↑ = more style influence          |
| Opening book size  | ~20   | Extend `OPENING_BOOK` in minimax.py |

---

## 🔧 Troubleshooting

| Issue | Fix |
|-------|-----|
| `CORS error` in browser | Backend must run on port 8000; Vite proxy handles the rest |
| `Invalid move` error | Use standard SAN notation: `e4`, `Nf3`, `O-O` (castling), `Qxd5` |
| Engine move is slow | Reduce `depth` in `main.py` `get_best_move(board, depth=2)` |
| `torch` import error | `pip install torch --index-url https://download.pytorch.org/whl/cpu` |
| Board not updating | Check browser console; backend FEN must be valid |

---

## 📦 Tech Stack

| Layer    | Tech                                        |
|----------|---------------------------------------------|
| Frontend | React 18, Vite, react-chessboard, chess.js  |
| Backend  | FastAPI, python-chess, Pydantic v2, Uvicorn |
| ML       | PyTorch, ResNet-style CNN, Huber loss       |
| Utilities| Pillow, NumPy                               |
