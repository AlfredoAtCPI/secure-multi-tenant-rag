import { TENANTS } from '../api'

export default function Sidebar({ activeTenant, onSelect }) {
  return (
    <aside className="w-56 flex-shrink-0 bg-surface border-r border-border flex flex-col">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-border">
        <div className="flex items-center gap-2">
          <span className="text-lg font-semibold tracking-tight text-light">SecureRAG</span>
          <span className="text-[10px] font-mono bg-lift text-muted px-1.5 py-0.5 rounded">demo</span>
        </div>
        <p className="text-xs text-muted mt-1">Multi-tenant isolation</p>
      </div>

      {/* Tenant list */}
      <nav className="flex-1 p-3 space-y-1">
        <p className="text-[10px] font-semibold uppercase tracking-widest text-muted px-2 mb-2">Tenants</p>
        {TENANTS.map((t) => {
          const active = activeTenant.id === t.id
          return (
            <button
              key={t.id}
              onClick={() => onSelect(t)}
              className="w-full text-left px-3 py-3 rounded-lg transition-all duration-150 group"
              style={{
                background: active ? t.accentDim : 'transparent',
                border: `1px solid ${active ? t.accent + '60' : 'transparent'}`,
              }}
            >
              <div className="flex items-center gap-2.5">
                {/* Tenant color dot */}
                <span
                  className="w-2 h-2 rounded-full flex-shrink-0"
                  style={{ background: active ? t.accent : '#4b5563' }}
                />
                <div>
                  <p
                    className="text-sm font-medium leading-none"
                    style={{ color: active ? t.accent : '#e2e8f0' }}
                  >
                    {t.name}
                  </p>
                  <p className="text-[11px] text-muted mt-0.5">{t.description}</p>
                </div>
              </div>
            </button>
          )
        })}
      </nav>

      {/* Security badge */}
      <div className="p-4 border-t border-border">
        <div className="flex items-center gap-2 text-xs text-muted">
          <svg className="w-3.5 h-3.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
          </svg>
          <span>JWT · pgvector isolation</span>
        </div>
      </div>
    </aside>
  )
}
