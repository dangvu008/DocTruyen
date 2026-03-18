import React from 'react'
import { useStore } from '../store'

const VOICE_COLORS = ['#b4a484', '#b84a2e', '#2d5a3d', '#c49a3a', '#3a4a5c']

export default function VoicePanel() {
  const {
    characters, voices, currentChapter, activeSegmentIndex,
    playbackSpeed, setSpeed, assignVoice, fetchVoices,
  } = useStore()

  const activeSegment = currentChapter?.segments?.[activeSegmentIndex]

  return (
    <div style={{
      background: 'var(--paper2)',
      borderLeft: '1px solid var(--border)',
      padding: 12,
      overflowY: 'auto',
      display: 'flex',
      flexDirection: 'column',
      gap: 16,
    }}>
      {/* Voice assignments */}
      <div>
        <SectionTitle>Giọng nhân vật</SectionTitle>
        {characters.length === 0 && (
          <div style={{ color: 'var(--faint)', fontSize: '0.75em', fontStyle: 'italic' }}>
            Chưa phân tích nhân vật
          </div>
        )}
        {characters.map((char, i) => (
          <div key={char.id} style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: '8px 6px',
            border: '1px solid var(--border)',
            borderRadius: 2,
            marginBottom: 6,
          }}>
            <div style={{
              width: 8, height: 8,
              borderRadius: '50%',
              flexShrink: 0,
              background: VOICE_COLORS[i % VOICE_COLORS.length],
            }} />
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <div style={{
                fontSize: '0.8em',
                color: 'var(--text)',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}>
                {char.name}
              </div>
              <div style={{ fontSize: '0.65em', color: 'var(--faint)' }}>
                {char.appearance_count} lần xuất hiện
              </div>
            </div>
            {/* Volume indicator */}
            <div style={{
              width: 40, height: 2,
              background: 'var(--border)',
              borderRadius: 1,
              position: 'relative',
            }}>
              <div style={{
                position: 'absolute',
                left: 0, top: 0, bottom: 0,
                width: `${70 + Math.random() * 25}%`,
                background: VOICE_COLORS[i % VOICE_COLORS.length],
                borderRadius: 1,
              }} />
            </div>
          </div>
        ))}
      </div>

      {/* Current emotion */}
      {activeSegment && activeSegment.emotion && (
        <div>
          <SectionTitle>Emotion đang phát</SectionTitle>
          <div style={{
            fontSize: '0.8em',
            color: 'var(--sepia-light)',
            padding: '6px 8px',
            background: '#1a1408',
            border: '1px solid var(--border)',
            borderRadius: 1,
          }}>
            {activeSegment.emotion}
            {activeSegment.speaker && ` — ${activeSegment.speaker}`}
          </div>
        </div>
      )}

      {/* Voice profile selector */}
      {characters.length > 0 && voices.length > 0 && (
        <div>
          <SectionTitle>Gán giọng</SectionTitle>
          {characters.slice(0, 5).map((char, i) => (
            <div key={char.id} style={{ marginBottom: 6 }}>
              <div style={{ fontSize: '0.7em', color: 'var(--faint)', marginBottom: 2 }}>
                {char.name}
              </div>
              <select
                value={char.voice_profile_id || ''}
                onChange={e => {
                  if (e.target.value) assignVoice(char.id, e.target.value)
                }}
                style={{
                  width: '100%',
                  fontSize: '0.75em',
                  padding: '3px 4px',
                  background: 'var(--paper3)',
                  border: '1px solid var(--border)',
                  color: 'var(--text)',
                  borderRadius: 1,
                }}
              >
                <option value="">-- Chọn giọng --</option>
                {voices.map(v => (
                  <option key={v.id} value={v.id}>{v.name}</option>
                ))}
              </select>
            </div>
          ))}
        </div>
      )}

      {/* Reading settings */}
      <div>
        <SectionTitle>Cài đặt đọc</SectionTitle>
        <div style={{ fontSize: '0.75em', color: 'var(--faint)', lineHeight: 2 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span>Tốc độ:</span>
            <select
              value={playbackSpeed}
              onChange={e => setSpeed(parseFloat(e.target.value))}
              style={{
                background: 'var(--paper3)',
                border: '1px solid var(--border)',
                color: 'var(--text)',
                fontSize: '1em',
                padding: '1px 4px',
                borderRadius: 1,
              }}
            >
              {[0.5, 0.75, 1.0, 1.25, 1.5, 2.0].map(s => (
                <option key={s} value={s}>{s}×</option>
              ))}
            </select>
          </div>
          <div>Khoảng lặng: 300ms</div>
          <div>Pre-gen: 2 đoạn</div>
          <div>Auto-scroll: bật</div>
        </div>
      </div>
    </div>
  )
}

function SectionTitle({ children }: { children: React.ReactNode }) {
  return (
    <div style={{
      fontSize: '0.65em',
      letterSpacing: '0.15em',
      textTransform: 'uppercase' as const,
      color: 'var(--faint)',
      marginBottom: 8,
      paddingBottom: 4,
      borderBottom: '1px solid var(--border)',
    }}>
      {children}
    </div>
  )
}
