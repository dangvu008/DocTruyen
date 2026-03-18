import { ChildProcess, spawn } from 'child_process'
import * as path from 'path'
import * as http from 'http'

const ENGINE_PORT = 9876
const HEALTH_URL = `http://127.0.0.1:${ENGINE_PORT}/health`
const MAX_RETRIES = 20
const RETRY_DELAY = 500

export class PythonBridge {
  private process: ChildProcess | null = null
  private isRunning = false

  async start(): Promise<void> {
    if (this.isRunning) return

    console.log('[PythonBridge] Starting Python engine...')

    const engineDir = path.resolve(__dirname, '../../engine')
    const pythonCmd = process.platform === 'win32' ? 'python' : 'python3'

    this.process = spawn(pythonCmd, ['-m', 'uvicorn', 'engine.main:app', '--host', '127.0.0.1', '--port', String(ENGINE_PORT)], {
      cwd: path.resolve(__dirname, '../..'),
      env: { ...process.env, PYTHONUNBUFFERED: '1' },
      stdio: ['ignore', 'pipe', 'pipe'],
    })

    this.process.stdout?.on('data', (data: Buffer) => {
      console.log(`[Engine] ${data.toString().trim()}`)
    })

    this.process.stderr?.on('data', (data: Buffer) => {
      console.error(`[Engine] ${data.toString().trim()}`)
    })

    this.process.on('exit', (code) => {
      console.log(`[PythonBridge] Engine exited with code ${code}`)
      this.isRunning = false
    })

    // Wait for health check
    const healthy = await this.waitForHealth()
    if (healthy) {
      this.isRunning = true
      console.log('[PythonBridge] Engine is ready')
    } else {
      console.error('[PythonBridge] Engine failed to start')
    }
  }

  async stop(): Promise<void> {
    if (this.process) {
      console.log('[PythonBridge] Stopping Python engine...')
      this.process.kill('SIGTERM')

      // Force kill after 5 seconds
      setTimeout(() => {
        if (this.process && !this.process.killed) {
          this.process.kill('SIGKILL')
        }
      }, 5000)

      this.process = null
      this.isRunning = false
    }
  }

  private waitForHealth(): Promise<boolean> {
    return new Promise((resolve) => {
      let retries = 0

      const check = () => {
        if (retries >= MAX_RETRIES) {
          resolve(false)
          return
        }

        const req = http.get(HEALTH_URL, (res) => {
          if (res.statusCode === 200) {
            resolve(true)
          } else {
            retries++
            setTimeout(check, RETRY_DELAY)
          }
        })

        req.on('error', () => {
          retries++
          setTimeout(check, RETRY_DELAY)
        })

        req.end()
      }

      setTimeout(check, 1000) // Initial delay
    })
  }

  get port(): number {
    return ENGINE_PORT
  }

  get running(): boolean {
    return this.isRunning
  }
}
