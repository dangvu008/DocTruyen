import { IpcMain, dialog } from 'electron'
import * as fs from 'fs'
import * as path from 'path'

const ENGINE_URL = 'http://127.0.0.1:9876'

export function registerIpcHandlers(ipcMain: IpcMain) {
  // File picker dialog
  ipcMain.handle('dialog:open-file', async () => {
    const result = await dialog.showOpenDialog({
      properties: ['openFile'],
      filters: [
        { name: 'Books', extensions: ['epub', 'pdf', 'txt'] },
        { name: 'All Files', extensions: ['*'] },
      ],
    })
    return result.canceled ? null : result.filePaths[0]
  })

  // WAV file picker for voice reference
  ipcMain.handle('dialog:open-audio', async () => {
    const result = await dialog.showOpenDialog({
      properties: ['openFile'],
      filters: [
        { name: 'Audio', extensions: ['wav', 'mp3', 'ogg'] },
      ],
    })
    return result.canceled ? null : result.filePaths[0]
  })

  // Read local file for import
  ipcMain.handle('file:read', async (_event, filePath: string) => {
    try {
      return fs.readFileSync(filePath)
    } catch {
      return null
    }
  })

  // Get engine URL
  ipcMain.handle('engine:url', () => ENGINE_URL)
}
