export function BackendOfflineBanner() {
  return (
    <div
      role="alert"
      className="rounded-lg border border-rose-300 bg-rose-50 p-4 text-sm text-rose-800"
    >
      <strong>Backend offline.</strong> The FastAPI server on port 8000 is not reachable.
      Start it with{' '}
      <code className="font-mono">cd backend &amp;&amp; uvicorn app.main:app --reload</code>{' '}
      and refresh.
    </div>
  );
}
