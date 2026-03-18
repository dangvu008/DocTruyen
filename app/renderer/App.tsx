import React, { useEffect } from 'react'
import { useStore } from './store'
import Library from './components/Library'
import Reader from './components/Reader'
import VoicePanel from './components/VoicePanel'
import PlayBar from './components/PlayBar'

export default function App() {
  const { checkEngine, fetchBooks, fetchVoices, error, clearError, engineConnected } = useStore()

  useEffect(() => {
    const init = async () => {
      await checkEngine()
      await fetchBooks()
      await fetchVoices()
    }
    init()
    // Poll engine health every 10s
    const interval = setInterval(checkEngine, 10000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      {/* Error banner */}
      {error && (
        <div style={{
          background: '#2a1008',
          borderBottom: '1px solid #5a2010',
          padding: '6px 16px',
          fontSize: '0.8em',
          color: '#d4a090',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}>
          <span>{error}</span>
          <button onClick={clearError} style={{
            background: 'none',
            border: 'none',
            color: '#8a6050',
            fontSize: '1em',
          }}>✕</button>
        </div>
      )}

      {/* Main 3-panel layout */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'var(--sidebar-width) 1fr var(--panel-width)',
        flex: 1,
        overflow: 'hidden',
      }}>
        <Library />
        <Reader />
        <VoicePanel />
      </div>

      {/* Playback bar */}
      <PlayBar />

      {/* Engine status indicator */}
      {!engineConnected && (
        <div style={{
          position: 'fixed',
          bottom: 'calc(var(--playbar-height) + 8px)',
          right: 8,
          background: '#2a1008',
          border: '1px solid #5a2010',
          padding: '4px 10px',
          borderRadius: 2,
          fontSize: '0.7em',
          color: '#8a6050',
        }}>
          Engine offline
        </div>
      )}
    </div>
  )
}
