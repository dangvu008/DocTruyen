/// <reference types="vite/client" />

interface ElectronAPI {
  openFileDialog: () => Promise<string | null>
  openAudioDialog: () => Promise<string | null>
  readFile: (path: string) => Promise<ArrayBuffer | null>
  getEngineUrl: () => Promise<string>
}

declare global {
  interface Window {
    electronAPI?: ElectronAPI
  }
}
