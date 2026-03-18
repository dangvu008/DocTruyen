import React, { useRef } from 'react'
import { useStore } from '../store'

const COVER_COLORS = ['#2a1a0a', '#0a1a10', '#0a0a1a', '#1a0a1a', '#1a1a0a']
const COVER_ACCENTS = ['#8b6914', '#2d5a3d', '#3a4a5c', '#5a3a5c', '#5a5a3a']

export default function Library() {
  const {
    books, chapters, currentBook, currentChapter,
    selectBook, selectChapter, importFile, isLoading,
  } = useStore()
  const fileRef = useRef<HTMLInputElement>(null)

  const handleImport = () => fileRef.current?.click()
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) importFile(file)
    e.target.value = ''
  }

  return (
    <div style={{
      background: 'var(--paper2)',
      borderRight: '1px solid var(--border)',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
    }}>
      {/* Book list */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '12px' }}>
        <SectionTitle>Thư viện</SectionTitle>

        {books.map((book, i) => (
          <div
            key={book.id}
            onClick={() => selectBook(book)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              padding: '6px 8px',
              borderRadius: 2,
              cursor: 'pointer',
              marginBottom: 2,
              background: currentBook?.id === book.id ? 'var(--border)' : 'transparent',
            }}
          >
            <div style={{
              width: 28, height: 38,
              borderRadius: 1,
              flexShrink: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '0.75em',
              background: COVER_COLORS[i % COVER_COLORS.length],
              color: COVER_ACCENTS[i % COVER_ACCENTS.length],
            }}>
              {book.title.charAt(0)}
            </div>
            <div style={{ overflow: 'hidden' }}>
              <div style={{
                fontSize: '0.85em',
                color: 'var(--text)',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}>{book.title}</div>
              <div style={{ fontSize: '0.7em', color: 'var(--faint)' }}>
                {book.author || 'Unknown'} · Ch.{book.chapter_count}
              </div>
            </div>
          </div>
        ))}

        {books.length === 0 && !isLoading && (
          <div style={{ color: 'var(--faint)', fontSize: '0.8em', textAlign: 'center', padding: '20px 0' }}>
            Chưa có truyện nào.
            <br />Bấm nút Import bên dưới.
          </div>
        )}
      </div>

      {/* Chapter list */}
      {currentBook && chapters.length > 0 && (
        <div style={{
          borderTop: '1px solid var(--border)',
          padding: '12px',
          maxHeight: '40%',
          overflowY: 'auto',
        }}>
          <SectionTitle>Chương</SectionTitle>
          {chapters.map(ch => (
            <div
              key={ch.id}
              onClick={() => selectChapter(ch)}
              style={{
                fontSize: '0.75em',
                color: currentChapter?.id === ch.id ? 'var(--sepia-light)' : 'var(--faint)',
                background: currentChapter?.id === ch.id ? '#1a1408' : 'transparent',
                padding: '4px 8px',
                marginBottom: 2,
                borderRadius: 1,
                cursor: 'pointer',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {currentChapter?.id === ch.id && '▶ '}
              Ch.{ch.chapter_num} — {ch.title || `Chương ${ch.chapter_num}`}
            </div>
          ))}
        </div>
      )}

      {/* Import button */}
      <div style={{
        borderTop: '1px solid var(--border)',
        padding: '8px 12px',
      }}>
        <input
          ref={fileRef}
          type="file"
          accept=".epub,.pdf,.txt"
          onChange={handleFileChange}
          style={{ display: 'none' }}
        />
        <button
          onClick={handleImport}
          disabled={isLoading}
          style={{
            width: '100%',
            background: 'var(--paper3)',
            border: '1px solid var(--border)',
            color: 'var(--text)',
            padding: '6px',
            borderRadius: 2,
            fontSize: '0.8em',
            letterSpacing: '0.05em',
          }}
        >
          {isLoading ? 'Đang xử lý...' : '+ Import sách'}
        </button>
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
