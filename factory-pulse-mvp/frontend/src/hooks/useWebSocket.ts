'use client'
import { useEffect, useRef } from 'react'
import { wsUrl } from '@/lib/api'
import { useStore } from '@/store/useStore'
import type { LiveEvent } from '@/lib/types'

export function useWebSocket() {
  const applyLiveEvent = useStore((s) => s.applyLiveEvent)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    let reconnectTimer: ReturnType<typeof setTimeout>

    function connect() {
      const ws = new WebSocket(wsUrl())
      wsRef.current = ws

      ws.onmessage = (msg) => {
        try {
          const event: LiveEvent = JSON.parse(msg.data)
          if (event.type === 'reading') applyLiveEvent(event)
        } catch {
          // ignore malformed messages
        }
      }

      ws.onclose = () => {
        // Reconnect after 3 seconds
        reconnectTimer = setTimeout(connect, 3000)
      }

      ws.onerror = () => ws.close()

      // Keepalive ping every 20s
      const ping = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send('ping')
      }, 20000)

      ws.addEventListener('close', () => clearInterval(ping))
    }

    connect()

    return () => {
      clearTimeout(reconnectTimer)
      wsRef.current?.close()
    }
  }, [applyLiveEvent])
}
