export const TENANTS = [
  {
    id: 'novapay',
    name: 'NovaPay',
    description: 'Fintech · Payments',
    accent: '#6366f1',
    accentDim: '#6366f120',
    placeholder: 'Ask about fees, chargebacks, fraud…',
  },
  {
    id: 'medilink',
    name: 'MediLink',
    description: 'Health · Patient Portal',
    accent: '#10b981',
    accentDim: '#10b98120',
    placeholder: 'Ask about appointments, billing, telehealth…',
  },
  {
    id: 'codenest',
    name: 'CodeNest',
    description: 'Dev Tools · Engineering KB',
    accent: '#f59e0b',
    accentDim: '#f59e0b20',
    placeholder: 'Ask about deployments, incidents, standards…',
  },
]

export async function fetchToken(tenantId) {
  const res = await fetch('/auth/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tenant_id: tenantId }),
  })
  if (!res.ok) throw new Error(`Token fetch failed for ${tenantId}`)
  const data = await res.json()
  return data.access_token
}

export async function queryRAG(token, question, topK = 5) {
  const res = await fetch('/query', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ question, top_k: topK }),
  })
  if (!res.ok) throw new Error('Query failed')
  return res.json()
}
