import { useEffect, useRef, useState } from 'react'
import { TENANTS, fetchToken, queryRAG } from './api'
import Sidebar from './components/Sidebar'
import Message from './components/Message'
import InputBar from './components/InputBar'

export default function App() {
  const [activeTenant, setActiveTenant] = useState(TENANTS[0])
  const [tokens, setTokens] = useState({})
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [tokenError, setTokenError] = useState(null)
  const bottomRef = useRef(null)

  // Fetch tokens for all tenants on mount
  useEffect(() => {
    async function loadTokens() {
      try {
        const pairs = await Promise.all(
          TENANTS.map(async (t) => [t.id, await fetchToken(t.id)])
        )
        setTokens(Object.fromEntries(pairs))
      } catch (err) {
        setTokenError('Could not reach the API. Is the server running?')
      }
    }
    loadTokens()
  }, [])

  // Scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function handleTenantSelect(tenant) {
    setActiveTenant(tenant)
    setMessages([]) // clear chat on tenant switch
  }

  async function handleSend(question) {
    const token = tokens[activeTenant.id]
    if (!token) return

    setMessages((m) => [
      ...m,
      { id: Date.now(), role: 'user', content: question },
      { id: Date.now() + 1, role: 'assistant', content: '', loading: true },
    ])
    setLoading(true)

    try {
      const result = await queryRAG(token, question)
      setMessages((m) => {
        const updated = [...m]
        const last = updated[updated.length - 1]
        last.loading = false
        last.content = result.answer
        last.sources = result.sources
        return updated
      })
    } catch {
      setMessages((m) => {
        const updated = [...m]
        const last = updated[updated.length - 1]
        last.loading = false
        last.content = 'Something went wrong. Please try again.'
        return updated
      })
    } finally {
      setLoading(false)
    }
  }

  const accent = activeTenant.accent

  return (
    <div className="flex h-full bg-base text-light">
      <Sidebar activeTenant={activeTenant} onSelect={handleTenantSelect} />

      {/* Main */}
      <div className="flex flex-col flex-1 min-w-0">
        {/* Header */}
        <header
          className="flex items-center justify-between px-6 py-4 border-b border-border bg-surface flex-shrink-0"
          style={{ borderBottomColor: accent + '40' }}
        >
          <div className="flex items-center gap-3">
            <span
              className="w-2.5 h-2.5 rounded-full"
              style={{ background: accent, boxShadow: `0 0 8px ${accent}` }}
            />
            <span className="font-semibold text-light">{activeTenant.name}</span>
            <span className="text-xs text-muted">{activeTenant.description}</span>
          </div>
          <div className="flex items-center gap-2 text-xs text-muted font-mono">
            <span className="px-2 py-1 rounded bg-lift border border-border">
              tenant_id: {activeTenant.id}
            </span>
          </div>
        </header>

        {tokenError && (
          <div className="mx-6 mt-4 px-4 py-3 rounded-lg bg-red-900/30 border border-red-500/40 text-red-300 text-sm">
            {tokenError}
          </div>
        )}

        {/* Chat */}
        <div className="flex-1 overflow-y-auto chat-scroll px-6 py-6 space-y-4">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <div
                className="w-14 h-14 rounded-2xl flex items-center justify-center mb-4"
                style={{ background: accent + '20', border: `1px solid ${accent}40` }}
              >
                <svg className="w-7 h-7" style={{ color: accent }} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                </svg>
              </div>
              <p className="text-light font-medium">{activeTenant.name} Knowledge Base</p>
              <p className="text-muted text-sm mt-1 max-w-sm">{activeTenant.placeholder}</p>
            </div>
          )}

          {messages.map((msg) => (
            <Message key={msg.id} msg={msg} accent={accent} />
          ))}
          <div ref={bottomRef} />
        </div>

        <InputBar
          onSend={handleSend}
          loading={loading}
          accent={accent}
          placeholder={activeTenant.placeholder}
        />
      </div>
    </div>
  )
}
