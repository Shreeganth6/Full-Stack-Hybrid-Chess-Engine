/**
 * StatusBar.jsx
 * -------------
 * Shows current turn, move number, and check/mate status.
 */

import React from 'react'

export default function StatusBar({ turn, moveNumber, isCheck, isGameOver, status, legalMoves }) {
  const turnLabel = isGameOver
    ? 'Game Over'
    : `${turn === 'white' ? '⬜ White' : '⬛ Black'} to move`

  const statusColor = isGameOver
    ? 'var(--clr-green)'
    : isCheck
    ? 'var(--clr-red)'
    : 'var(--clr-muted)'

  return (
    <div style={{
      display:'flex',
      alignItems:'center',
      justifyContent:'space-between',
      padding:'8px 14px',
      background:'var(--clr-surface)',
      border:'1px solid var(--clr-border)',
      borderRadius:'var(--radius-md)',
      marginTop:8,
    }}>
      {/* Turn & status */}
      <div style={{ display:'flex', alignItems:'center', gap:10 }}>
        {/* Colour dot */}
        <div style={{
          width:11, height:11, borderRadius:'50%',
          background: isGameOver ? 'var(--clr-green)' : turn === 'white' ? '#f0d9b5' : '#333',
          border: '1.5px solid var(--clr-border2)',
          flexShrink:0,
        }} />
        <span style={{ fontSize:13, fontWeight:500, color: statusColor }}>
          {status || turnLabel}
        </span>
      </div>

      {/* Move number + legal move count */}
      <div style={{ display:'flex', gap:14 }}>
        <Chip label="Move" value={moveNumber} />
        {!isGameOver && <Chip label="Legal" value={legalMoves.length} />}
      </div>
    </div>
  )
}

function Chip({ label, value }) {
  return (
    <div style={{ display:'flex', alignItems:'baseline', gap:4 }}>
      <span style={{ fontSize:10, textTransform:'uppercase', letterSpacing:.5, color:'var(--clr-muted)', fontWeight:600 }}>{label}</span>
      <span style={{ fontSize:13, fontWeight:500, fontFamily:'var(--font-mono)', color:'var(--clr-accent)' }}>{value}</span>
    </div>
  )
}
