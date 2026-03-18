const ENGINE_URL = 'http://127.0.0.1:9876'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const resp = await fetch(`${ENGINE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!resp.ok) {
    const text = await resp.text()
    throw new Error(`API error ${resp.status}: ${text}`)
  }
  return resp.json()
}

// ── Types ──

export interface Book {
  id: string
  title: string
  author: string | null
  source_type: string | null
  cover_path: string | null
  last_position: string | null
  chapter_count: number
}

export interface Chapter {
  id: string
  chapter_num: number
  title: string | null
  has_text: boolean
  has_parsed: boolean
}

export interface ChapterDetail {
  id: string
  chapter_num: number
  title: string | null
  raw_text: string | null
  segments: Segment[]
}

export interface Segment {
  text: string
  type: 'dialogue' | 'narration'
  speaker: string | null
  emotion: string | null
  confidence: number
}

export interface Character {
  id: string
  name: string
  aliases: string[]
  appearance_count: number
  voice_profile_id: string | null
}

export interface VoiceProfile {
  id: string
  name: string
  ref_audio_path: string | null
  speed: number
  volume: number
  default_emotion: string | null
}

export interface AnalyzeResult {
  chapter_id: string
  segment_count: number
  dialogue_count: number
  narration_count: number
  characters_found: Array<{ name: string; count: number; gender: string | null }>
}

// ── API functions ──

export const api = {
  // Books
  listBooks: () => request<Book[]>('/api/books/'),

  getBook: (id: string) => request<Book>(`/api/books/${id}`),

  deleteBook: (id: string) => request<{ ok: boolean }>(`/api/books/${id}`, { method: 'DELETE' }),

  importFile: async (file: File): Promise<Book> => {
    const form = new FormData()
    form.append('file', file)
    const resp = await fetch(`${ENGINE_URL}/api/books/import/file`, { method: 'POST', body: form })
    if (!resp.ok) throw new Error(`Import failed: ${resp.status}`)
    return resp.json()
  },

  importText: async (title: string, text: string, author?: string): Promise<Book> => {
    const form = new FormData()
    form.append('title', title)
    form.append('text', text)
    if (author) form.append('author', author)
    const resp = await fetch(`${ENGINE_URL}/api/books/import/text`, { method: 'POST', body: form })
    if (!resp.ok) throw new Error(`Import failed: ${resp.status}`)
    return resp.json()
  },

  // Chapters
  listChapters: (bookId: string) => request<Chapter[]>(`/api/books/${bookId}/chapters`),

  getChapter: (bookId: string, chapterId: string) =>
    request<ChapterDetail>(`/api/books/${bookId}/chapters/${chapterId}`),

  // NLP
  analyzeChapter: (bookId: string, chapterId: string) =>
    request<AnalyzeResult>(`/api/nlp/analyze/${bookId}/${chapterId}`, { method: 'POST' }),

  analyzeBook: (bookId: string) =>
    request<{ book_id: string; chapters_analyzed: number }>(`/api/nlp/analyze-book/${bookId}`, { method: 'POST' }),

  getCharacters: (bookId: string) => request<Character[]>(`/api/nlp/characters/${bookId}`),

  // Voices
  listVoices: () => request<VoiceProfile[]>('/api/voices/'),

  createDefaultVoices: () => request<{ created: string[] }>('/api/voices/create-defaults', { method: 'POST' }),

  assignVoice: (characterId: string, voiceProfileId: string) =>
    request<{ ok: boolean }>('/api/voices/assign', {
      method: 'POST',
      body: JSON.stringify({ character_id: characterId, voice_profile_id: voiceProfileId }),
    }),

  // TTS
  ttsHealth: () => request<{ available: boolean }>('/api/tts/health'),

  synthesizeUrl: (text: string, voiceProfileId?: string, emotionTags?: string) => {
    const params = new URLSearchParams({ text })
    if (voiceProfileId) params.set('voice_profile_id', voiceProfileId)
    if (emotionTags) params.set('emotion_tags', emotionTags)
    return `${ENGINE_URL}/api/tts/synthesize`
  },

  // Health
  health: () => request<{ status: string }>('/health'),
}
