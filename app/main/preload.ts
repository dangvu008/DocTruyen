import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('electronAPI', {
  openFileDialog: () => ipcRenderer.invoke('dialog:open-file'),
  openAudioDialog: () => ipcRenderer.invoke('dialog:open-audio'),
  readFile: (path: string) => ipcRenderer.invoke('file:read', path),
  getEngineUrl: () => ipcRenderer.invoke('engine:url'),
})
