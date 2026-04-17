/**
 * chessApi.js
 * ----------
 * Thin Axios wrapper around the FastAPI backend.
 * All functions return the parsed response data or throw on error.
 */

import axios from 'axios'

// Use Vite proxy in dev; set VITE_API_BASE in .env for production.
const BASE = import.meta.env.VITE_API_BASE || ''

const api = axios.create({
  baseURL: BASE,
  timeout: 30_000,
  headers: { 'Content-Type': 'application/json' },
})

// ─────────────────────────────────────────────
// GET /health
// ─────────────────────────────────────────────
export async function fetchHealth() {
  const { data } = await api.get('/health')
  return data
}

// ─────────────────────────────────────────────
// POST /next-move
//
// Request:  { moves: "e4 e5 Nf3 Nc6" }  OR  { fen: "..." }
// Response: { best_move, fen, board_ascii, reason,
//             legal_moves, is_check, is_checkmate,
//             is_stalemate, turn, move_number }
// ─────────────────────────────────────────────
export async function fetchNextMove({ moves = '', fen = null }) {
  const payload = fen ? { fen } : { moves }
  const { data } = await api.post('/next-move', payload)
  return data
}

// ─────────────────────────────────────────────
// POST /validate-move
//
// Request:  { fen: "...", move: "e4" }
// Response: { legal: bool, new_fen: "..." | null }
// ─────────────────────────────────────────────
export async function validateMove({ fen, move }) {
  const { data } = await api.post('/validate-move', { fen, move })
  return data
}

// ─────────────────────────────────────────────
// GET /opening-book
// ─────────────────────────────────────────────
export async function fetchOpeningBook() {
  const { data } = await api.get('/opening-book')
  return data
}

// ─────────────────────────────────────────────
// Error parser — extract clean message
// ─────────────────────────────────────────────
export function parseApiError(err) {
  if (err?.response?.data?.detail) return err.response.data.detail
  if (err?.message) return err.message
  return 'Unexpected error — please try again.'
}
