import { useState } from 'react'

export default function InputBar({ onSend, loading, accent, placeholder }) {
  const [value, setValue] = useState('')

  function handleSubmit(e) {
    e.preventDefault()
    const q = value.trim()
    if (!q || loading) return
    onSend(q)
    setValue('')
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex items-end gap-2 p-4 border-t border-border bg-surface"
    >
      <textarea
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSubmit(e)
          }
        }}
        placeholder={placeholder}
        rows={1}
        disabled={loading}
        className="flex-1 resize-none bg-lift border border-border rounded-xl px-4 py-2.5 text-sm text-light placeholder-muted focus:outline-none focus:border-opacity-60 transition-colors disabled:opacity-50"
        style={{ '--tw-border-opacity': 1, borderColor: value ? accent + '60' : undefined }}
      />
      <button
        type="submit"
        disabled={loading || !value.trim()}
        className="flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center transition-all disabled:opacity-40"
        style={{ background: accent }}
      >
        {loading ? (
          <svg className="w-4 h-4 animate-spin text-white" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
          </svg>
        ) : (
          <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
          </svg>
        )}
      </button>
    </form>
  )
}
