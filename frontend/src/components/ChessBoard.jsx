/**
 * ChessBoard.jsx
 * --------------
 * Interactive chessboard using react-chessboard.
 * Highlights: last move, hints, checks.
 */

import React, { useMemo } from 'react'
import { Chessboard } from 'react-chessboard'

const COLORS = {
  lastFrom:  'rgba(170, 162, 58, 0.7)',
  lastTo:    'rgba(205, 210, 106, 0.8)',
  hintFrom:  'rgba(91, 155, 213, 0.45)',
  hintTo:    'rgba(91, 155, 213, 0.75)',
  checkSq:   'rgba(224, 92, 92, 0.7)',
}

export default function ChessBoard({
  fen,
  lastMove,
  hint,
  isCheck,
  isGameOver,
  loading,
  playerColor,
  onPieceDrop,
  onPromotionCheck,
  onPromotionPieceSelect,
}) {
  // Build square highlight map
  const customSquareStyles = useMemo(() => {
    const styles = {}

    if (lastMove?.from) styles[lastMove.from] = { backgroundColor: COLORS.lastFrom }
    if (lastMove?.to)   styles[lastMove.to]   = { backgroundColor: COLORS.lastTo   }
    if (hint?.from)     styles[hint.from]      = { backgroundColor: COLORS.hintFrom }
    if (hint?.to)       styles[hint.to]        = { backgroundColor: COLORS.hintTo   }

    return styles
  }, [lastMove, hint])

  return (
    <div style={{
      position:  'relative',
      borderRadius: 8,
      overflow:  'hidden',
      boxShadow: 'var(--shadow-board)',
      opacity:   loading ? 0.65 : 1,
      transition: 'opacity .2s',
      // Subtle gold border
      outline: '1.5px solid rgba(193,155,91,.25)',
    }}>
      <Chessboard
        id="main-board"
        position={fen}
        onPieceDrop={onPieceDrop}
        onPromotionCheck={onPromotionCheck}
        onPromotionPieceSelect={onPromotionPieceSelect}
        promotionToSquare={null}
        boardOrientation={playerColor}
        customSquareStyles={customSquareStyles}
        boardWidth={480}
        customDarkSquareStyle={{ backgroundColor: '#b58863' }}
        customLightSquareStyle={{ backgroundColor: '#f0d9b5' }}
        animationDuration={200}
        areArrowsAllowed={false}
        showBoardNotation
      />

      {/* Drag-disabled overlay when game is over or loading */}
      {(isGameOver || loading) && (
        <div style={{
          position: 'absolute', inset: 0,
          cursor: isGameOver ? 'not-allowed' : 'wait',
          zIndex: 10,
        }} />
      )}
    </div>
  )
}
