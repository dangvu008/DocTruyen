import React from 'react'
import { useStore } from '../store'

export default function PlayBar() {
  const {
    isPlaying, play, pause, nextSegment, prevSegment,
    activeSegmentIndex, currentChapter, playbackSpeed, setSpeed,
  } = useStore()

  const totalSegments = currentChapter?.segments?.length || 0
  const progress = totalSegments > 0 ? ((activeSegmentIndex + 1) / totalSegments) * 100 : 0

  const formatTime = (segIndex: number, total: number) => {
    // Estimate ~5s per segment
    const current = segIndex * 5
    const totalTime = total * 5
    const fmt = (s: number) => {
      const m = Math.floor(s / 60)
      const sec = s % 60
      return `${m}:${sec.toString().padStart(2, '0')}`
    }
    return `${fmt(current)} / ${fmt(totalTime)}`
  }

  return (
    <div style={{
      height: 'var(--playbar-height)',
      background: 'var(--paper3)',
      borderTop: '1px solid var(--border)',
      padding: '0 20px',
      display: 'flex',
      alignItems: 'center',
      gap: 16,
      flexShrink: 0,
    }}>
      {/* Transport controls */}
      <BtnIcon onClick={prevSegment} title="Previous">⏮</BtnIcon>

      <button
        onClick={isPlaying ? pause : play}
        title={isPlaying ? 'Pause' : 'Play'}
        style={{
          width: 32, height: 32,
          background: 'var(--sepia)',
          border: 'none',
          borderRadius: '50%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: '#fff',
          fontSize: '0.8em',
          cursor: 'pointer',
        }}
      >
        {isPlaying ? '⏸' : '▶'}
      </button>

      <BtnIcon onClick={nextSegment} title="Next">⏭</BtnIcon>

      {/* Progress bar */}
      <div
        style={{
          flex: 1,
          height: 3,
          background: 'var(--border)',
          borderRadius: 2,
          position: 'relative',
          cursor: 'pointer',
        }}
        onClick={(e) => {
          if (totalSegments === 0) return
          const rect = e.currentTarget.getBoundingClientRect()
          const pct = (e.clientX - rect.left) / rect.width
          const idx = Math.round(pct * (totalSegments - 1))
          useStore.getState().setActiveSegment(idx)
        }}
      >
        <div style={{
          position: 'absolute',
          left: 0, top: 0, bottom: 0,
          width: `${progress}%`,
          background: 'linear-gradient(90deg, var(--sepia), var(--sepia-light))',
          borderRadius: 2,
          transition: 'width 0.3s ease',
        }} />
      </div>

      {/* Time */}
      <span style={{ fontSize: '0.75em', color: 'var(--faint)', minWidth: 80, textAlign: 'center' }}>
        {formatTime(activeSegmentIndex, totalSegments)}
      </span>

      {/* Speed */}
      <button
        onClick={() => {
          const speeds = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
          const idx = speeds.indexOf(playbackSpeed)
          const next = speeds[(idx + 1) % speeds.length]
          setSpeed(next)
        }}
        style={{
          background: 'none',
          border: '1px solid var(--border)',
          color: 'var(--muted)',
          padding: '2px 8px',
          borderRadius: 2,
          fontSize: '0.75em',
          cursor: 'pointer',
        }}
      >
        {playbackSpeed}×
      </button>

      {/* Volume icon */}
      <BtnIcon onClick={() => {}} title="Volume">🔊</BtnIcon>
    </div>
  )
}

function BtnIcon({ onClick, title, children }: { onClick: () => void; title: string; children: React.ReactNode }) {
  return (
    <button
      onClick={onClick}
      title={title}
      style={{
        background: 'none',
        border: 'none',
        color: 'var(--muted)',
        fontSize: '1em',
        cursor: 'pointer',
        padding: '2px 6px',
      }}
    >
      {children}
    </button>
  )
}
