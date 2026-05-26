import { useState } from 'react'

function SourceChips({ sources, accent }) {
  const [expanded, setExpanded] = useState(false)

  if (!sources || sources.length === 0) return null

  return (
    <div className="mt-2.5">
      <button
        onClick={() => setExpanded((v) => !v)}
        className="flex items-center gap-1.5 text-xs text-muted hover:text-light transition-colors"
      >
        <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <span>{sources.length} source{sources.length !== 1 ? 's' : ''}</span>
        <svg
          className={`w-3 h-3 transition-transform ${expanded ? 'rotate-180' : ''}`}
          fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {expanded && (
        <div className="mt-2 space-y-1.5">
          {sources.map((s) => (
            <div
              key={s.id}
              className="flex items-start gap-2.5 px-3 py-2 rounded-lg bg-base border border-border"
            >
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-light truncate">{s.title}</p>
                <p className="text-[11px] text-muted mt-0.5 line-clamp-2 font-mono">{s.content}</p>
              </div>
              <span
                className="flex-shrink-0 text-[10px] font-mono px-1.5 py-0.5 rounded"
                style={{ color: accent, background: accent + '20' }}
              >
                {(s.score * 100).toFixed(0)}%
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function Message({ msg, accent }) {
  const isUser = msg.role === 'user'

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div
          className="max-w-[75%] px-4 py-2.5 rounded-2xl rounded-tr-sm text-sm text-white"
          style={{ background: accent }}
        >
          {msg.content}
        </div>
      </div>
    )
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[85%]">
        {/* AI bubble */}
        <div className="px-4 py-3 rounded-2xl rounded-tl-sm bg-surface border border-border text-sm text-light leading-relaxed">
          {msg.loading ? (
            <span className="text-muted">
              Thinking<span className="blink">▋</span>
            </span>
          ) : (
            msg.content
          )}
        </div>
        {/* Sources inline below */}
        {!msg.loading && msg.sources && (
          <div className="px-1">
            <SourceChips sources={msg.sources} accent={accent} />
          </div>
        )}
      </div>
    </div>
  )
}
