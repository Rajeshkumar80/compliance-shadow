import { useEffect, useState } from 'react';
import { getSourcesCatalog, scrapeOfficialSourceUrl } from '../api';
import type { ScrapeUrlResponse, SourceCatalogResponse } from '../types';

export function SourcesPage() {
  const [catalog, setCatalog] = useState<SourceCatalogResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [url, setUrl] = useState('https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf');
  const [authority, setAuthority] = useState('CERT-In');
  const [scraping, setScraping] = useState(false);
  const [scrapeResult, setScrapeResult] = useState<ScrapeUrlResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function loadCatalog() {
      try {
        const data = await getSourcesCatalog();
        if (active) setCatalog(data);
      } catch (err: unknown) {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load sources catalog');
      } finally {
        if (active) setLoading(false);
      }
    }
    void loadCatalog();
    return () => {
      active = false;
    };
  }, []);

  async function handleScrape(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setScrapeResult(null);
    setScraping(true);
    try {
      const result = await scrapeOfficialSourceUrl(url.trim(), authority.trim() || 'Official India Source');
      setScrapeResult(result);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Live URL scrape failed');
    } finally {
      setScraping(false);
    }
  }

  return (
    <section className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-text">Official Indian Sources</h1>
        <p className="mt-1 text-sm text-muted">
          SSRF-guarded HTTPS scraper supporting HTML, PDF, and embedded SEBI/RBI iframe PDFs.
        </p>
      </header>

      <form onSubmit={handleScrape} className="space-y-4 rounded-xl border border-border bg-surface p-5">
        <div className="grid gap-4 md:grid-cols-3">
          <div className="md:col-span-2">
            <label htmlFor="scrape-url-input" className="block text-xs font-semibold text-muted">
              Official Indian Government / Regulator URL (HTTPS only)
            </label>
            <input
              id="scrape-url-input"
              type="url"
              required
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-text focus:border-primary focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="scrape-authority-input" className="block text-xs font-semibold text-muted">
              Authority
            </label>
            <input
              id="scrape-authority-input"
              type="text"
              required
              value={authority}
              onChange={(e) => setAuthority(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-text focus:border-primary focus:outline-none"
            />
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={scraping}
            className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-bg transition hover:bg-primary/90 disabled:opacity-50"
          >
            {scraping ? 'Scraping…' : 'Scrape Official URL'}
          </button>
          {catalog && (
            <span className="text-xs text-muted">
              {catalog.authorities.length} authorities configured · {catalog.cached_file_count} cached files
            </span>
          )}
        </div>
      </form>

      {error && (
        <div className="rounded-lg border border-accent/40 bg-accent/10 px-4 py-3 text-sm text-accent">
          {error}
        </div>
      )}

      {scrapeResult && (
        <div className="space-y-2 rounded-xl border border-primary/40 bg-surface p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-primary">Scraped & Stored ({scrapeResult.source_id})</h2>
            <span className="text-xs text-muted">
              {scrapeResult.chars.toLocaleString()} chars · injection hits neutralized: {scrapeResult.prompt_injection_hits}
            </span>
          </div>
          <p className="text-sm font-medium text-text">{scrapeResult.title}</p>
          {scrapeResult.resolved_pdf_url && (
            <p className="text-xs text-muted">Resolved embedded PDF: {scrapeResult.resolved_pdf_url}</p>
          )}
          <pre className="max-h-40 overflow-auto rounded-lg border border-border bg-bg p-3 text-xs text-muted">
            {scrapeResult.preview}
          </pre>
        </div>
      )}

      <div className="rounded-xl border border-border bg-surface p-5">
        <h2 className="mb-3 text-sm font-semibold text-text">Configured Fetch Catalog & Latest Status</h2>
        {loading ? (
          <p className="text-sm text-muted">Loading configured portals…</p>
        ) : !catalog?.latest_fetch_log.length ? (
          <p className="text-sm text-muted">No fetch history recorded yet.</p>
        ) : (
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border text-muted">
                <tr>
                  <th className="py-2 pr-3">Authority</th>
                  <th className="py-2 pr-3">URL</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2">Chars</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {catalog.latest_fetch_log.map((row) => (
                  <tr key={row.url}>
                    <td className="py-2 pr-3 font-semibold text-text">{row.authority}</td>
                    <td className="max-w-xs truncate py-2 pr-3 text-muted" title={row.url}>
                      <a
                        href={row.url}
                        target="_blank"
                        rel="noreferrer"
                        className="hover:text-primary hover:underline"
                      >
                        {row.url}
                      </a>
                    </td>
                    <td className="py-2 pr-3">
                      <span
                        className={`rounded px-2 py-0.5 font-medium ${
                          row.status === 'success'
                            ? 'bg-primary/15 text-primary'
                            : 'bg-accent/15 text-accent'
                        }`}
                      >
                        {row.status}
                      </span>
                    </td>
                    <td className="py-2 text-muted">{row.chars ?? '0'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
