import { app, BrowserWindow, ipcMain } from 'electron'
import * as path from 'path'
import { PythonBridge } from './python-bridge'
import { registerIpcHandlers } from './ipc'

let mainWindow: BrowserWindow | null = null
let pythonBridge: PythonBridge | null = null

const isDev = !app.isPackaged

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1000,
    minHeight: 700,
    title: 'NarrateStudio',
    backgroundColor: '#1c1812',
    titleBarStyle: 'hiddenInset',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  })

  if (isDev) {
    mainWindow.loadURL('http://localhost:5173')
    mainWindow.webContents.openDevTools({ mode: 'detach' })
  } else {
    mainWindow.loadFile(path.join(__dirname, '../renderer/dist/index.html'))
  }

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

app.whenReady().then(async () => {
  // Start Python backend
  pythonBridge = new PythonBridge()
  await pythonBridge.start()

  // Register IPC handlers
  registerIpcHandlers(ipcMain)

  createWindow()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow()
    }
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('before-quit', async () => {
  if (pythonBridge) {
    await pythonBridge.stop()
  }
})
