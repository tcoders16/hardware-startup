'use client'
import { useEffect, useRef, useState } from 'react'
import { sendChat } from '@/lib/api'
import { useStore } from '@/store/useStore'

const STARTERS = [
  'Machine 1 ma su problem chhe?',
  'Check Machine 2 hydraulic pressure',
  'Which machine needs attention?',
]

export function ChatPanel() {
  const chat           = useStore((s) => s.chat)
  const chatLoading    = useStore((s) => s.chatLoading)
  const pushChat       = useStore((s) => s.pushChat)
  const setChatLoading = useStore((s) => s.setChatLoading)

  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chat])

  async function submit(text: string) {
    if (!text.trim() || chatLoading) return
    const msg = text.trim()
    setInput('')
    pushChat({ role: 'user', content: msg, timestamp: new Date().toISOString() })
    setChatLoading(true)
    try {
      const res = await sendChat(msg)
      pushChat({ role: 'assistant', content: res.reply, timestamp: new Date().toISOString() })
    } catch {
      pushChat({ role: 'assistant', content: '[error] backend unreachable', timestamp: new Date().toISOString() })
    } finally {
      setChatLoading(false)
    }
  }

  return (
    <div className="border border-hair bg-surface rounded-md flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-hair shrink-0">
        <span className="label">Query interface</span>
        <span className="data text-[10px] text-mute">{chat.length}</span>
      </div>

      {/* Thread */}
      <div className="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-5">
        {chat.length === 0 && (
          <div className="flex flex-col gap-3">
            <span className="label">Suggested queries</span>
            <div className="flex flex-col gap-2">
              {STARTERS.map((s) => (
                <button
                  key={s}
                  onClick={() => submit(s)}
                  className="text-left text-[12px] text-dim border border-hair rounded-sm px-3 py-2.5 hover:border-hair-strong hover:text-primary transition-colors data"
                >
                  &gt; {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {chat.map((m, i) => (
          <div key={i} className="flex flex-col gap-1.5">
            <div className="flex items-center gap-2.5">
              <span className={`label-strong ${m.role === 'user' ? 'text-primary' : 'text-dim'}`}>
                {m.role === 'user' ? 'OPERATOR' : 'KAVACH'}
              </span>
              <span className="data text-[10px] text-faint">
                {new Date(m.timestamp).toLocaleTimeString('en-GB', { hour12: false })}
              </span>
            </div>
            <div className={`text-[13px] leading-relaxed whitespace-pre-wrap pl-3 border-l-2
              ${m.role === 'user' ? 'border-hair-strong text-primary' : 'border-hair text-primary'}`}>
              {m.content}
            </div>
          </div>
        ))}

        {chatLoading && (
          <div className="flex flex-col gap-1.5">
            <span className="label-strong text-dim">KAVACH</span>
            <div className="text-[12px] pl-3 border-l-2 border-hair text-mute data">
              <span className="animate-pulse">awaiting response...</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => { e.preventDefault(); submit(input) }}
        className="flex border-t border-hair shrink-0"
      >
        <span className="data text-mute px-4 py-3 text-[13px] border-r border-hair">&gt;</span>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="enter query..."
          className="flex-1 bg-transparent px-4 py-3 text-[13px] text-primary placeholder:text-mute focus:outline-none data"
          disabled={chatLoading}
        />
        <button
          type="submit"
          disabled={!input.trim() || chatLoading}
          className="px-5 data text-[10px] text-dim hover:text-primary disabled:text-faint border-l border-hair tracking-[0.18em] transition-colors uppercase font-mono font-medium"
        >
          Send
        </button>
      </form>
    </div>
  )
}
