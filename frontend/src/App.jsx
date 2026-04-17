/**
 * App.jsx
 * -------
 * Root component. Assembles the chess bot UI:
 *   Left  → Board + StatusBar
 *   Right → EnginePanel, MoveHistory, ControlPanel
 */

import React, { useEffect, useState } from 'react'
import { Chess } from 'chess.js'
import ChessBoard    from './components/ChessBoard.jsx'
import EnginePanel   from './components/EnginePanel.jsx'
import MoveHistory   from './components/MoveHistory.jsx'
import ControlPanel  from './components/ControlPanel.jsx'
import StatusBar     from './components/StatusBar.jsx'
import { useChessGame } from './hooks/useChessGame.js'
import { fetchHealth } from './api/chessApi.js'

export default function App() {
  const [backendOk, setBackendOk] = useState(null)   // null=checking, true=ok, false=down

  // Check backend on mount
  useEffect(() => {
    fetchHealth()
      .then(() => setBackendOk(true))
      .catch(() => setBackendOk(false))
  }, [])

  const {
    fen, history, lastMove, hint,
    engineInfo, status, error, loading,
    isGameOver, turn, legalMoves, playerColor, setPlayerColor,
    applyUserMove, getEngineMove, getHint,
    loadPGN, resetGame, undoMove,
  } = useChessGame()

  // Auto-play the engine move if it's the bot's turn
  useEffect(() => {
    if (turn !== playerColor && !isGameOver && !loading && backendOk) {
      getEngineMove()
    }
  }, [turn, playerColor, isGameOver, loading, backendOk, getEngineMove])

  // Promotion detection
  const onPromotionCheck = (sourceSquare, targetSquare) => {
    const game = new Chess(fen)
    const moves = game.moves({ square: sourceSquare, verbose: true })
    return moves.some(m => m.to === targetSquare && m.promotion)
  }

  // Handle promotion dialog choice
  const onPromotionPieceSelect = (piece, sourceSquare, targetSquare) => {
    // piece format: 'wQ', 'bN' -> extract 'q', 'n'
    const promo = piece[1].toLowerCase()
    const game = new Chess(fen)
    const moves = game.moves({ square: sourceSquare, verbose: true })
    const match = moves.find(m => m.to === targetSquare && m.promotion === promo)
    if (match) {
      applyUserMove(match.san)
      return true
    }
    return false
  }

  // Allow drag-and-drop piece moves directly on the board
  const handlePieceDrop = (sourceSquare, targetSquare) => {
    if (onPromotionCheck(sourceSquare, targetSquare)) {
        return false // Let react-chessboard promotion dialog handle this
    }

    // Build SAN from squares using chess.js
    const game = new Chess(fen)
    const moves = game.moves({ square: sourceSquare, verbose: true })
    const match  = moves.find(m => m.to === targetSquare)
    if (!match) return false
    applyUserMove(match.san)
    return true
  }

  // Parse move number from FEN
  const moveNumber = parseInt(fen.split(' ')[5]) || 1
  const isCheck    = status === 'Check!'

  return (
    <div style={{
      minHeight:'100vh',
      display:'flex',
      flexDirection:'column',
      alignItems:'center',
      padding:'1.5rem 1rem 3rem',
    }}>

      {/* ── Header ── */}
      <header style={{ textAlign:'center', marginBottom:'1.75rem', maxWidth:820 }}>
        <h1 style={{
          fontFamily:'var(--font-display)',
          fontSize:'clamp(26px, 5vw, 40px)',
          fontWeight:400,
          letterSpacing:'-0.5px',
          color:'var(--clr-accent2)',
          marginBottom:4,
        }}>
          ♟ Chess Bot
        </h1>
        <p style={{ fontSize:13, color:'var(--clr-muted)' }}>
          Hybrid Minimax (depth 3) + CNN style model · ~1350 Elo
        </p>

        {/* Backend status pill */}
        <div style={{ marginTop:8, display:'flex', justifyContent:'center', gap:8 }}>
          {backendOk === null && <Pill color="#888">Connecting to backend…</Pill>}
          {backendOk === true  && <Pill color="var(--clr-green)">Backend online</Pill>}
          {backendOk === false && (
            <Pill color="var(--clr-red)">
              Backend offline — start FastAPI on port 8000
            </Pill>
          )}
        </div>
      </header>

      {/* ── Main layout ── */}
      <div style={{
        display:'flex',
        gap:'1.5rem',
        alignItems:'flex-start',
        justifyContent:'center',
        width:'100%',
        maxWidth:920,
        flexWrap:'wrap',
      }}>

        {/* ── Left: Board ── */}
        <div style={{ flexShrink:0 }}>
          <div style={{ marginBottom: 12, display: 'flex', justifyContent: 'center', gap: 10 }}>
            <button
              onClick={() => { setPlayerColor('white'); resetGame(); }}
              style={{
                padding: '6px 12px', fontSize: 13, borderRadius: 6, fontWeight: 600,
                background: playerColor === 'white' ? 'var(--clr-accent)' : 'transparent',
                color: playerColor === 'white' ? '#111' : 'var(--clr-muted)',
                border: `1px solid ${playerColor === 'white' ? 'var(--clr-accent)' : 'var(--clr-border)'}`,
                cursor: 'pointer'
              }}
            >Play White</button>
            <button
              onClick={() => { setPlayerColor('black'); resetGame(); }}
              style={{
                padding: '6px 12px', fontSize: 13, borderRadius: 6, fontWeight: 600,
                background: playerColor === 'black' ? 'var(--clr-accent)' : 'transparent',
                color: playerColor === 'black' ? '#111' : 'var(--clr-muted)',
                border: `1px solid ${playerColor === 'black' ? 'var(--clr-accent)' : 'var(--clr-border)'}`,
                cursor: 'pointer'
              }}
            >Play Black</button>
          </div>
          <ChessBoard
            fen={fen}
            lastMove={lastMove}
            hint={hint}
            isCheck={isCheck}
            isGameOver={isGameOver}
            loading={loading}
            playerColor={playerColor}
            onPieceDrop={handlePieceDrop}
            onPromotionCheck={onPromotionCheck}
            onPromotionPieceSelect={onPromotionPieceSelect}
          />
          <StatusBar
            turn={turn}
            moveNumber={moveNumber}
            isCheck={isCheck}
            isGameOver={isGameOver}
            status={status}
            legalMoves={legalMoves}
          />
        </div>

        {/* ── Right: Sidebar ── */}
        <div style={{
          width: 290,
          display:'flex',
          flexDirection:'column',
          gap:'0.85rem',
          minWidth: 260,
        }}>
          <EnginePanel
            engineInfo={engineInfo}
            hint={hint}
            loading={loading}
            status={status}
            isGameOver={isGameOver}
          />
          <MoveHistory history={history} />
          <ControlPanel
            fen={fen}
            loading={loading}
            isGameOver={isGameOver}
            turn={turn}
            error={error}
            onApplyMove={applyUserMove}
            onEngineMove={getEngineMove}
            onHint={getHint}
            onUndo={undoMove}
            onReset={resetGame}
            onLoadPGN={loadPGN}
          />
        </div>
      </div>

      {/* ── Footer ── */}
      <footer style={{
        marginTop:'2.5rem',
        fontSize:11.5,
        color:'var(--clr-muted)',
        textAlign:'center',
        opacity:.6,
      }}>
        Chess Bot · FastAPI + python-chess + PyTorch · React + react-chessboard
      </footer>
    </div>
  )
}

function Pill({ color, children }) {
  return (
    <span style={{
      fontSize:11, padding:'2px 10px',
      borderRadius:99,
      border:`1px solid ${color}55`,
      background:`${color}18`,
      color,
      fontWeight:500,
    }}>
      {children}
    </span>
  )
}
