/**
 * useChessGame.js
 * ---------------
 * Central game-state hook. Owns the Chess.js instance, move history,
 * highlighted squares, and all API interactions.
 */

import { useState, useCallback, useRef } from 'react'
import { Chess } from 'chess.js'
import { fetchNextMove, validateMove, parseApiError } from '../api/chessApi'

const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'

export function useChessGame() {
  const gameRef  = useRef(new Chess())     // chess.js instance (source of truth)
  const [fen,     setFen]     = useState(START_FEN)
  const [history, setHistory] = useState([])  // SAN string array
  const [lastMove, setLastMove] = useState(null)  // { from, to }
  const [hint,     setHint]   = useState(null)    // { from, to, san, reason }
  const [engineInfo, setEngineInfo] = useState(null) // { move, reason }
  const [status,   setStatus] = useState('')     // game status text
  const [error,    setError]  = useState('')
  const [loading,  setLoading] = useState(false)
  const [playerColor, setPlayerColor] = useState('white')

  // ── Sync React state from Chess.js instance ──
  const syncState = useCallback(() => {
    const g = gameRef.current
    setFen(g.fen())
    setHistory(g.history())

    // Determine game status
    if (g.isCheckmate())       setStatus('Checkmate!')
    else if (g.isStalemate())  setStatus('Stalemate — draw.')
    else if (g.isDraw())       setStatus('Draw.')
    else if (g.isCheck())      setStatus('Check!')
    else                       setStatus('')
  }, [])

  // ── Apply a move typed by the user ──
  const applyUserMove = useCallback(async (san) => {
    setError('')
    setHint(null)

    // Try locally first (chess.js)
    const g = gameRef.current
    try {
      const result = g.move(san)
      if (!result) throw new Error('Illegal move')
      setLastMove({ from: result.from, to: result.to })
      syncState()
      return true
    } catch {
      // Fall back to backend validation for ambiguous SAN
      try {
        const resp = await validateMove({ fen: g.fen(), move: san })
        if (resp.legal && resp.new_fen) {
          // Re-create game from new FEN (backend resolved the move)
          gameRef.current = new Chess(resp.new_fen)
          syncState()
          return true
        } else {
          setError(resp.error || `"${san}" is not a legal move in this position.`)
          return false
        }
      } catch (err) {
        setError(parseApiError(err))
        return false
      }
    }
  }, [syncState])

  // ── Ask the engine for its best move and play it ──
  const getEngineMove = useCallback(async () => {
    setError('')
    setHint(null)
    setLoading(true)
    setEngineInfo(null)

    try {
      const resp = await fetchNextMove({ fen: gameRef.current.fen() })

      // Apply the returned move
      const g = gameRef.current
      const moveResult = g.move(resp.best_move)
      if (!moveResult) {
        // Engine returned a move chess.js doesn't recognise (e.g. promotion suffix)
        gameRef.current = new Chess(resp.fen)
      }

      setLastMove(
        moveResult ? { from: moveResult.from, to: moveResult.to } : null
      )
      setEngineInfo({ move: resp.best_move, reason: resp.reason })
      syncState()
    } catch (err) {
      setError(parseApiError(err))
    } finally {
      setLoading(false)
    }
  }, [syncState])

  // ── Request a hint (engine suggests but does NOT play) ──
  const getHint = useCallback(async () => {
    setError('')
    setLoading(true)

    try {
      const resp = await fetchNextMove({ fen: gameRef.current.fen() })
      // Parse from/to from the move SAN via chess.js
      const testGame = new Chess(gameRef.current.fen())
      const moveResult = testGame.move(resp.best_move)
      setHint({
        san:    resp.best_move,
        from:   moveResult?.from ?? null,
        to:     moveResult?.to   ?? null,
        reason: resp.reason,
      })
    } catch (err) {
      setError(parseApiError(err))
    } finally {
      setLoading(false)
    }
  }, [])

  // ── Load a full PGN / move sequence ──
  const loadPGN = useCallback(async (pgn) => {
    setError('')
    setLoading(true)

    try {
      const newGame = new Chess()
      const tokens  = pgn.trim().split(/\s+/)
      for (const token of tokens) {
        // Skip move numbers like "1." "2."
        if (/^\d+\./.test(token)) continue
        const result = newGame.move(token)
        if (!result) {
          setError(`Invalid move in PGN: "${token}"`)
          setLoading(false)
          return false
        }
      }
      gameRef.current = newGame
      setLastMove(null)
      setHint(null)
      setEngineInfo(null)
      syncState()
      return true
    } catch (err) {
      setError(parseApiError(err))
      return false
    } finally {
      setLoading(false)
    }
  }, [syncState])

  // ── Reset to starting position ──
  const resetGame = useCallback(() => {
    gameRef.current = new Chess()
    setFen(START_FEN)
    setHistory([])
    setLastMove(null)
    setHint(null)
    setEngineInfo(null)
    setStatus('')
    setError('')
    setLoading(false)
  }, [])

  // ── Undo last two half-moves (user + engine) ──
  const undoMove = useCallback(() => {
    const g = gameRef.current
    g.undo()  // undo engine
    g.undo()  // undo user
    setLastMove(null)
    setHint(null)
    setEngineInfo(null)
    syncState()
  }, [syncState])

  const game       = gameRef.current
  const isGameOver = game.isGameOver()
  const turn       = game.turn() === 'w' ? 'white' : 'black'

  return {
    fen, history, lastMove, hint,
    engineInfo, status, error, loading,
    isGameOver, turn, playerColor, setPlayerColor,
    legalMoves: game.moves(),
    applyUserMove, getEngineMove, getHint,
    loadPGN, resetGame, undoMove,
  }
}
