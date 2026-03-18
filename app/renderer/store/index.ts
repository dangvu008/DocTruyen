import { create } from 'zustand'
import { api, Book, Chapter, ChapterDetail, Segment, Character, VoiceProfile } from './api'

interface AppState {
  // Library
  books: Book[]
  chapters: Chapter[]
  characters: Character[]
  voices: VoiceProfile[]

  // Reader
  currentBook: Book | null
  currentChapter: ChapterDetail | null
  activeSegmentIndex: number

  // Playback
  isPlaying: boolean
  playbackSpeed: number
  currentTime: number
  totalTime: number

  // UI
  isLoading: boolean
  error: string | null
  engineConnected: boolean

  // Actions — Library
  fetchBooks: () => Promise<void>
  selectBook: (book: Book) => Promise<void>
  selectChapter: (chapter: Chapter) => Promise<void>
  importFile: (file: File) => Promise<void>
  deleteBook: (bookId: string) => Promise<void>

  // Actions — NLP
  analyzeCurrentChapter: () => Promise<void>
  fetchCharacters: () => Promise<void>

  // Actions — Voices
  fetchVoices: () => Promise<void>
  assignVoice: (characterId: string, voiceProfileId: string) => Promise<void>

  // Actions — Playback
  play: () => void
  pause: () => void
  nextSegment: () => void
  prevSegment: () => void
  setSpeed: (speed: number) => void
  setActiveSegment: (index: number) => void

  // Actions — System
  checkEngine: () => Promise<void>
  clearError: () => void
}

export const useStore = create<AppState>((set, get) => ({
  // Initial state
  books: [],
  chapters: [],
  characters: [],
  voices: [],
  currentBook: null,
  currentChapter: null,
  activeSegmentIndex: 0,
  isPlaying: false,
  playbackSpeed: 1.0,
  currentTime: 0,
  totalTime: 0,
  isLoading: false,
  error: null,
  engineConnected: false,

  // Library actions
  fetchBooks: async () => {
    try {
      const books = await api.listBooks()
      set({ books })
    } catch (e: any) {
      set({ error: e.message })
    }
  },

  selectBook: async (book: Book) => {
    set({ currentBook: book, currentChapter: null, chapters: [], characters: [], activeSegmentIndex: 0 })
    try {
      const [chapters, characters] = await Promise.all([
        api.listChapters(book.id),
        api.getCharacters(book.id),
      ])
      set({ chapters, characters })
    } catch (e: any) {
      set({ error: e.message })
    }
  },

  selectChapter: async (chapter: Chapter) => {
    if (!get().currentBook) return
    set({ isLoading: true, activeSegmentIndex: 0 })
    try {
      const detail = await api.getChapter(get().currentBook!.id, chapter.id)
      set({ currentChapter: detail, isLoading: false })
    } catch (e: any) {
      set({ error: e.message, isLoading: false })
    }
  },

  importFile: async (file: File) => {
    set({ isLoading: true })
    try {
      await api.importFile(file)
      await get().fetchBooks()
      set({ isLoading: false })
    } catch (e: any) {
      set({ error: e.message, isLoading: false })
    }
  },

  deleteBook: async (bookId: string) => {
    try {
      await api.deleteBook(bookId)
      if (get().currentBook?.id === bookId) {
        set({ currentBook: null, currentChapter: null, chapters: [], characters: [] })
      }
      await get().fetchBooks()
    } catch (e: any) {
      set({ error: e.message })
    }
  },

  // NLP actions
  analyzeCurrentChapter: async () => {
    const { currentBook, currentChapter } = get()
    if (!currentBook || !currentChapter) return
    set({ isLoading: true })
    try {
      await api.analyzeChapter(currentBook.id, currentChapter.id)
      // Reload chapter to get segments
      const detail = await api.getChapter(currentBook.id, currentChapter.id)
      const characters = await api.getCharacters(currentBook.id)
      set({ currentChapter: detail, characters, isLoading: false })
    } catch (e: any) {
      set({ error: e.message, isLoading: false })
    }
  },

  fetchCharacters: async () => {
    const { currentBook } = get()
    if (!currentBook) return
    try {
      const characters = await api.getCharacters(currentBook.id)
      set({ characters })
    } catch (e: any) {
      set({ error: e.message })
    }
  },

  // Voice actions
  fetchVoices: async () => {
    try {
      const voices = await api.listVoices()
      set({ voices })
    } catch (e: any) {
      set({ error: e.message })
    }
  },

  assignVoice: async (characterId: string, voiceProfileId: string) => {
    try {
      await api.assignVoice(characterId, voiceProfileId)
      await get().fetchCharacters()
    } catch (e: any) {
      set({ error: e.message })
    }
  },

  // Playback actions
  play: () => set({ isPlaying: true }),
  pause: () => set({ isPlaying: false }),

  nextSegment: () => {
    const { currentChapter, activeSegmentIndex } = get()
    if (currentChapter && activeSegmentIndex < currentChapter.segments.length - 1) {
      set({ activeSegmentIndex: activeSegmentIndex + 1 })
    }
  },

  prevSegment: () => {
    const { activeSegmentIndex } = get()
    if (activeSegmentIndex > 0) {
      set({ activeSegmentIndex: activeSegmentIndex - 1 })
    }
  },

  setSpeed: (speed: number) => set({ playbackSpeed: speed }),
  setActiveSegment: (index: number) => set({ activeSegmentIndex: index }),

  // System
  checkEngine: async () => {
    try {
      await api.health()
      set({ engineConnected: true })
    } catch {
      set({ engineConnected: false })
    }
  },

  clearError: () => set({ error: null }),
}))
