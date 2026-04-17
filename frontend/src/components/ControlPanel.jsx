/**
 * ControlPanel.jsx
 * ----------------
 * Input area for manual moves, PGN loading, and action buttons.
 */

import React, { useState, useRef } from 'react'

export default function ControlPanel({
  fen,
  loading,
  isGameOver,
  turn,
  error,
  onApplyMove,
  onEngineMove,
  onHint,
  onUndo,
  onReset,
  onLoadPGN,
}) {
  const [moveInput, setMoveInput] = useState('')
  const [pgnInput,  setPgnInput]  = useState('')
  const [showFen,   setShowFen]   = useState(false)
  const moveRef = useRef(null)

  const handleApply = async (e) => {
    e?.preventDefault()
    const san = moveInput.trim()
    if (!san) return
    const ok = await onApplyMove(san)
    if (ok) {
      setMoveInput('')
      moveRef.current?.focus()
    }
  }

  const handleLoadPGN = async () => {
    const pgn = pgnInput.trim()
    if (!pgn) return
    const ok = await onLoadPGN(pgn)
    if (ok) setPgnInput('')
  }

  const disabled = loading || isGameOver

  return (
    <div style={{ display:'flex', flexDirection:'column', gap:10 }}>

      {/* ── Your move ── */}
      <div className="card">
        <SectionLabel>Your move</SectionLabel>
        <form onSubmit={handleApply} style={{ display:'flex', gap:7, marginBottom:8 }}>
          <input
            ref={moveRef}
            value={moveInput}
            onChange={e => setMoveInput(e.target.value)}
            placeholder={`${turn === 'white' ? 'White' : 'Black'} to move… e.g. e4`}
            disabled={disabled}
            style={{ flex:1 }}
            autoComplete="off"
            spellCheck={false}
          />
          <button type="submit" disabled={disabled || !moveInput.trim()}>
            Play
          </button>
        </form>

        {error && (
          <div style={{
            padding:'7px 10px', borderRadius:7,
            background:'rgba(224,92,92,.1)',
            border:'1px solid rgba(224,92,92,.25)',
            fontSize:12, color:'var(--clr-red)',
            marginBottom:8,
          }}>
            {error}
          </div>
        )}

        <div style={{ display:'flex', flexDirection:'column', gap:7 }}>
          {/* Engine move — primary CTA */}
          <button
            onClick={onEngineMove}
            disabled={disabled}
            style={{
              background: disabled ? undefined : 'rgba(193,155,91,.1)',
              borderColor: 'rgba(193,155,91,.35)',
              color: 'var(--clr-accent2)',
              padding:'9px 14px',
              fontSize:13.5,
            }}
            className={loading ? 'pulsing' : ''}
          >
            {loading ? '⚙ Engine thinking…' : '⚙ Get Engine Move'}
          </button>

          {/* Secondary actions */}
          <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:7 }}>
            <button onClick={onHint}  disabled={disabled} title="Show suggested move without playing it">
              💡 Hint
            </button>
            <button onClick={onUndo}  disabled={loading || isGameOver} title="Undo last 2 half-moves">
              ↩ Undo
            </button>
          </div>

          <button onClick={onReset} disabled={loading} style={{ color:'var(--clr-muted)' }}>
            ↺ New Game
          </button>
        </div>
      </div>

      {/* ── Load PGN ── */}
      <div className="card">
        <SectionLabel>Load PGN sequence</SectionLabel>
        <textarea
          value={pgnInput}
          onChange={e => setPgnInput(e.target.value)}
          placeholder="e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 …"
          rows={3}
          disabled={loading}
          style={{ width:'100%', marginBottom:8, resize:'vertical', fontSize:12 }}
        />
        <button
          onClick={handleLoadPGN}
          disabled={loading || !pgnInput.trim()}
          style={{ width:'100%' }}
        >
          Load Position →
        </button>
      </div>

      {/* ── FEN display ── */}
      <div className="card" style={{ padding:'8px 12px' }}>
        <button
          onClick={() => setShowFen(v => !v)}
          style={{ border:'none', background:'none', padding:0, color:'var(--clr-muted)', fontSize:12, display:'flex', alignItems:'center', gap:6 }}
        >
          <span style={{ fontSize:10, letterSpacing:.5, fontWeight:600, textTransform:'uppercase' }}>FEN</span>
          <span style={{ fontSize:10 }}>{showFen ? '▲' : '▼'}</span>
        </button>
        {showFen && (
          <p style={{
            marginTop:6, fontFamily:'var(--font-mono)',
            fontSize:10.5, color:'var(--clr-muted)',
            wordBreak:'break-all', lineHeight:1.5,
            userSelect:'all',
          }}>
            {fen}
          </p>
        )}
      </div>
    </div>
  )
}

function SectionLabel({ children }) {
  return (
    <p style={{
      fontSize:10, fontWeight:600, letterSpacing:.6,
      textTransform:'uppercase', color:'var(--clr-muted)',
      marginBottom:10,
    }}>
      {children}
    </p>
  )
}
