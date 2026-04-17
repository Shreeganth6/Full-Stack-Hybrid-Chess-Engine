/**
 * MoveHistory.jsx
 * ---------------
 * Renders the full move list in standard two-column chess notation.
 * Auto-scrolls to the latest move.
 */

import React, { useEffect, useRef } from 'react'

export default function MoveHistory({ history }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [history.length])

  if (!history.length) {
    return (
      <div className="card">
        <Label>Move history</Label>
        <p style={{ fontSize:12.5, color:'var(--clr-muted)', fontStyle:'italic' }}>
          No moves yet.
        </p>
      </div>
    )
  }

  // Group into pairs: [[w, b], [w, b], ...]
  const pairs = []
  for (let i = 0; i < history.length; i += 2) {
    pairs.push([history[i], history[i + 1]])
  }

  return (
    <div className="card" style={{ padding:'1rem 1.1rem' }}>
      <Label>Move history</Label>
      <div style={{
        display:'grid',
        gridTemplateColumns:'26px 1fr 1fr',
        gap:'1px 4px',
        maxHeight:148,
        overflowY:'auto',
        fontSize:12.5,
        fontFamily:'var(--font-mono)',
      }}>
        {pairs.map(([w, b], i) => {
          const moveNum = i + 1
          const isLastPair  = i === pairs.length - 1
          const wIsLast = isLastPair
          const bIsLast = isLastPair && b !== undefined

          return (
            <React.Fragment key={moveNum}>
              {/* Move number */}
              <span style={{ color:'var(--clr-muted)', textAlign:'right', paddingRight:4, paddingTop:2 }}>
                {moveNum}.
              </span>
              {/* White */}
              <span style={{
                padding:'1px 6px', borderRadius:4,
                background: wIsLast && !b ? 'rgba(193,155,91,.15)' : 'transparent',
                color: wIsLast && !b ? 'var(--clr-accent2)' : 'var(--clr-text)',
                fontWeight: wIsLast && !b ? 500 : 400,
              }}>
                {w}
              </span>
              {/* Black */}
              <span style={{
                padding:'1px 6px', borderRadius:4,
                background: bIsLast ? 'rgba(193,155,91,.15)' : 'transparent',
                color: bIsLast ? 'var(--clr-accent2)' : 'var(--clr-text)',
                fontWeight: bIsLast ? 500 : 400,
              }}>
                {b ?? ''}
              </span>
            </React.Fragment>
          )
        })}
        <div ref={bottomRef} style={{ gridColumn:'1/-1' }} />
      </div>
    </div>
  )
}

function Label({ children }) {
  return (
    <p style={{
      fontSize:10, fontWeight:600, letterSpacing:.6,
      textTransform:'uppercase', color:'var(--clr-muted)',
      marginBottom:8,
    }}>
      {children}
    </p>
  )
}
