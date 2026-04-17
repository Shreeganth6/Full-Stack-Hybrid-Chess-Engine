/**
 * EnginePanel.jsx
 * ---------------
 * Displays the engine's chosen move, explanation, and hint.
 */

import React from 'react'

export default function EnginePanel({ engineInfo, hint, loading, status, isGameOver }) {
  const showGameOver = isGameOver && status

  return (
    <div className="card" style={{ minHeight: 130 }}>
      {/* Header */}
      <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:12 }}>
        <div style={{
          width:34, height:34, borderRadius:8,
          background:'rgba(193,155,91,.15)',
          border:'1px solid rgba(193,155,91,.3)',
          display:'flex', alignItems:'center', justifyContent:'center',
          fontSize:18,
        }}>⚙</div>
        <div>
          <p style={{ fontSize:12, fontWeight:600, letterSpacing:.5, textTransform:'uppercase', color:'var(--clr-accent)', margin:0 }}>Engine</p>
          <p style={{ fontSize:11, color:'var(--clr-muted)', margin:0 }}>~1350 Elo · Minimax + CNN</p>
        </div>
      </div>

      {/* Game over */}
      {showGameOver && (
        <div style={{
          padding:'8px 12px', borderRadius:8,
          background:'rgba(76,175,125,.12)',
          border:'1px solid rgba(76,175,125,.3)',
          fontSize:14, fontWeight:500, color:'var(--clr-green)',
        }}>
          {status}
        </div>
      )}

      {/* Loading spinner */}
      {loading && !showGameOver && (
        <div style={{ display:'flex', alignItems:'center', gap:10, color:'var(--clr-muted)' }} className="pulsing">
          <div style={{
            width:18, height:18, borderRadius:'50%',
            border:'2px solid var(--clr-border2)',
            borderTopColor:'var(--clr-accent)',
            animation:'spin .8s linear infinite',
          }}/>
          <span style={{ fontSize:13 }}>Engine thinking…</span>
        </div>
      )}

      {/* Engine move result */}
      {engineInfo && !loading && !showGameOver && (
        <div className="fade-in">
          <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:10 }}>
            <div style={{
              fontFamily:'var(--font-mono)',
              fontSize:22, fontWeight:500,
              background:'rgba(193,155,91,.1)',
              border:'1px solid rgba(193,155,91,.25)',
              borderRadius:8, padding:'4px 14px',
              color:'var(--clr-accent2)',
              letterSpacing:1,
            }}>
              {engineInfo.move}
            </div>
            <span style={{
              fontSize:10, fontWeight:600, letterSpacing:.6,
              textTransform:'uppercase', color:'var(--clr-green)',
              padding:'2px 7px', background:'rgba(76,175,125,.1)',
              border:'1px solid rgba(76,175,125,.25)', borderRadius:99,
            }}>Played</span>
          </div>
          <p style={{ fontSize:12.5, color:'var(--clr-muted)', lineHeight:1.6, margin:0 }}>
            {engineInfo.reason}
          </p>
        </div>
      )}

      {/* Hint */}
      {hint && !loading && !showGameOver && (
        <div className="fade-in" style={{
          marginTop: engineInfo ? 12 : 0,
          padding:'10px 12px',
          borderRadius:8,
          background:'rgba(91,155,213,.07)',
          border:'1px solid rgba(91,155,213,.2)',
        }}>
          <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:5 }}>
            <span style={{ fontSize:11, fontWeight:600, letterSpacing:.5, textTransform:'uppercase', color:'var(--clr-info)' }}>Hint</span>
            <span style={{ fontFamily:'var(--font-mono)', fontWeight:500, color:'var(--clr-info)', fontSize:14 }}>{hint.san}</span>
          </div>
          <p style={{ fontSize:12, color:'var(--clr-muted)', margin:0, lineHeight:1.55 }}>
            {hint.reason}
          </p>
        </div>
      )}

      {/* Empty state */}
      {!engineInfo && !hint && !loading && !showGameOver && (
        <p style={{ fontSize:12.5, color:'var(--clr-muted)', fontStyle:'italic' }}>
          Click "Engine Move" to see the bot play, or "Hint" for a suggestion.
        </p>
      )}

      {/* Spinner keyframe */}
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  )
}
