import { useEffect, useState } from 'react'

function App() {
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>('loading')

  useEffect(() => {
    fetch('/api/health')
      .then((res) => res.json())
      .then((data) => {
        if (data.status === 'ok') setStatus('ok')
        else setStatus('error')
      })
      .catch(() => setStatus('error'))
  }, [])

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-md p-8 max-w-md w-full text-center">
        <h1 className="text-2xl font-bold text-gray-900 mb-4">Compliance Shadow</h1>
        <p className="text-gray-600 mb-6">India-only regulatory compliance platform</p>
        <div className={`inline-flex items-center px-4 py-2 rounded-full text-sm font-medium ${
          status === 'ok' ? 'bg-green-100 text-green-800' :
          status === 'error' ? 'bg-red-100 text-red-800' :
          'bg-yellow-100 text-yellow-800'
        }`}>
          {status === 'ok' && <span className="mr-2">●</span>}
          {status === 'loading' && <span className="mr-2 animate-pulse">●</span>}
          {status === 'error' && <span className="mr-2">●</span>}
          {status === 'ok' && 'Backend: Connected'}
          {status === 'loading' && 'Backend: Connecting...'}
          {status === 'error' && 'Backend: Disconnected'}
        </div>
        <p className="mt-4 text-xs text-gray-400">
          Build agent running on branch: overnight/build
        </p>
      </div>
    </div>
  )
}

export default App