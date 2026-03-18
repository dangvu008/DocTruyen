import React, { useEffect, useRef } from 'react'
import { useStore } from '../store'

const SPEAKER_COLORS: Record<number, { border: string; text: string }> = {
  0: { border: 'var(--speaker-1)', text: 'var(--speaker-1-text)' },
  1: { border: 'var(--speaker-2)', text: 'var(--speaker-2-text)' },
  2: { border: 'var(--speaker-3)', text: 'var(--speaker-3-text)' },
}

export default function Reader() {
  const {
    currentBook, currentChapter, activeSegmentIndex,
    isPlaying, analyzeCurrentChapter, isLoading,
    setActiveSegment,
  } = useStore()
  const containerRef = useRef<HTMLDivElement>(null)
  const activeRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to active segment
  useEffect(() => {
    if (activeRef.current && isPlaying) {
      activeRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [activeSegmentIndex, isPlaying])

  // Build speaker→color index
  const speakerIndex = new Map<string, number>()
  if (currentChapter?.segments) {
    let idx = 0
    for (const seg of currentChapter.segments) {
      if (seg.speaker && !speakerIndex.has(seg.speaker)) {
        speakerIndex.set(seg.speaker, idx % 3)
        idx++
      }
    }
  }

  if (!currentBook) {
    return (
      <div style={{
        background: 'var(--paper)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: 'var(--faint)',
        fontSize: '0.9em',
        fontStyle: 'italic',
      }}>
        Chọn một cuốn truyện để bắt đầu đọc
      </div>
    )
  }

  if (!currentChapter) {
    return (
      <div style={{
        background: 'var(--paper)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: 'var(--faint)',
        fontSize: '0.9em',
        fontStyle: 'italic',
      }}>
        Chọn chương để đọc
      </div>
    )
  }

  const segments = currentChapter.segments
  const hasSegments = segments && segments.length > 0

  return (
    <div
      ref={containerRef}
      style={{
        background: 'var(--paper)',
        overflowY: 'auto',
        padding: '32px 40px',
      }}
    >
      {/* Chapter title */}
      <h2 style={{
        fontFamily: "'Playfair Display', Georgia, serif",
        fontSize: '1.4em',
        color: 'var(--text-bright)',
        marginBottom: 24,
        fontWeight: 700,
      }}>
        {currentChapter.title || `Chương ${currentChapter.chapter_num}`}
      </h2>

      {/* Analyze button if no segments */}
      {!hasSegments && (
        <div style={{ marginBottom: 24 }}>
          <button
            onClick={analyzeCurrentChapter}
            disabled={isLoading}
            style={{
              background: 'var(--sepia)',
              border: 'none',
              color: '#fff',
              padding: '8px 20px',
              borderRadius: 2,
              fontSize: '0.85em',
              letterSpacing: '0.05em',
            }}
          >
            {isLoading ? 'Đang phân tích...' : 'Phân tích hội thoại (NLP)'}
          </button>
        </div>
      )}

      {/* Segments (analyzed) */}
      {hasSegments && segments.map((seg, i) => {
        const isActive = i === activeSegmentIndex
        const isDialogue = seg.type === 'dialogue'
        const colorIdx = seg.speaker ? speakerIndex.get(seg.speaker) ?? 0 : 0
        const colors = SPEAKER_COLORS[colorIdx]

        return (
          <div
            key={i}
            ref={isActive ? activeRef : undefined}
            onClick={() => setActiveSegment(i)}
            style={{
              marginBottom: 12,
              fontSize: '0.9em',
              lineHeight: 1.9,
              cursor: 'pointer',
              borderRadius: 2,
              transition: 'background 0.2s',
              ...(isDialogue ? {
                background: isActive ? 'rgba(200,180,140,0.08)' : 'rgba(200,180,140,0.03)',
                borderLeft: `2px solid ${colors.border}`,
                paddingLeft: 12,
                color: colors.text,
              } : {
                color: isActive ? 'var(--text)' : 'var(--text-dim)',
                paddingLeft: 14,
                background: isActive ? 'rgba(200,180,140,0.04)' : 'transparent',
              }),
            }}
          >
            {/* Speaker tag */}
            {isDialogue && seg.speaker && (
              <div style={{
                fontSize: '0.6em',
                letterSpacing: '0.12em',
                textTransform: 'uppercase' as const,
                marginBottom: 2,
                opacity: 0.7,
                color: colors.border,
              }}>
                — {seg.speaker}{seg.emotion ? ` ${seg.emotion}` : ''}
              </div>
            )}
            {seg.text}
          </div>
        )
      })}

      {/* Raw text fallback */}
      {!hasSegments && currentChapter.raw_text && (
        <div style={{
          color: 'var(--text-dim)',
          fontSize: '0.9em',
          lineHeight: 1.9,
          whiteSpace: 'pre-wrap',
        }}>
          {currentChapter.raw_text}
        </div>
      )}
    </div>
  )
}
