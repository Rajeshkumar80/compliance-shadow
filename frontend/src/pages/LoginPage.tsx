import { useState } from 'react';
import { saveBusinessProfile } from '../api';
import type { OrgProfile } from '../types';

export const PROFILE_STORAGE_KEY = 'cs_org_profile';

const DEFAULT_PROFILE: OrgProfile = {
  legal_name: 'Demo India Fintech Pvt Ltd',
  sector: 'fintech',
  turnover_band: '10-50Cr',
  size_class: 'small',
  product_type: 'SaaS / Payments',
  handles_personal_data: true,
  handles_payments: true,
  uses_cloud: true,
  exports: false,
};

interface LoginPageProps {
  initialProfile: OrgProfile | null;
  onComplete: (profile: OrgProfile) => void;
}

export function LoginPage({ initialProfile, onComplete }: LoginPageProps) {
  const [profile, setProfile] = useState<OrgProfile>(initialProfile ?? DEFAULT_PROFILE);
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    try {
      localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(profile));
      await saveBusinessProfile(profile).catch(() => undefined);
      onComplete(profile);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="mx-auto max-w-2xl">
      <header className="mb-6">
        <span className="inline-block rounded-full border border-primary/40 bg-primary/15 px-3 py-1 text-xs font-semibold text-primary">
          India-only (IN) · Demo session
        </span>
        <h1 className="mt-2 text-2xl font-bold text-text">Organisation Profile</h1>
        <p className="mt-1 text-sm text-muted">
          Enter your organisation details to filter applicable Indian regulatory obligations. No password required for this demo session.
        </p>
      </header>

      <form
        onSubmit={handleSubmit}
        className="space-y-5 rounded-xl border border-border bg-surface p-6"
      >
        <div>
          <label htmlFor="org-name" className="block text-sm font-semibold text-text">
            Organisation legal name
          </label>
          <input
            id="org-name"
            type="text"
            required
            value={profile.legal_name}
            onChange={(e) => setProfile({ ...profile, legal_name: e.target.value })}
            className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-text focus:border-primary focus:outline-none"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="org-sector" className="block text-sm font-semibold text-text">
              Sector
            </label>
            <select
              id="org-sector"
              value={profile.sector}
              onChange={(e) => setProfile({ ...profile, sector: e.target.value })}
              className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-text focus:border-primary focus:outline-none"
            >
              <option value="fintech">FinTech / Financial Services</option>
              <option value="saas">SaaS / Technology</option>
              <option value="ecommerce">E-Commerce</option>
              <option value="healthcare">Healthcare</option>
              <option value="manufacturing">Manufacturing</option>
            </select>
          </div>

          <div>
            <label htmlFor="org-size" className="block text-sm font-semibold text-text">
              MSME / Enterprise Size
            </label>
            <select
              id="org-size"
              value={profile.size_class}
              onChange={(e) =>
                setProfile({
                  ...profile,
                  size_class: e.target.value as OrgProfile['size_class'],
                })
              }
              className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-text focus:border-primary focus:outline-none"
            >
              <option value="micro">Micro</option>
              <option value="small">Small</option>
              <option value="medium">Medium</option>
              <option value="large">Large</option>
            </select>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="org-turnover" className="block text-sm font-semibold text-text">
              Annual Turnover Band (INR)
            </label>
            <select
              id="org-turnover"
              value={profile.turnover_band}
              onChange={(e) => setProfile({ ...profile, turnover_band: e.target.value })}
              className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-text focus:border-primary focus:outline-none"
            >
              <option value="<5Cr">Under ₹5 Cr</option>
              <option value="5-10Cr">₹5 Cr – ₹10 Cr</option>
              <option value="10-50Cr">₹10 Cr – ₹50 Cr</option>
              <option value="50-250Cr">₹50 Cr – ₹250 Cr</option>
              <option value=">250Cr">Above ₹250 Cr</option>
            </select>
          </div>

          <div>
            <label htmlFor="org-product" className="block text-sm font-semibold text-text">
              Primary Product Type
            </label>
            <input
              id="org-product"
              type="text"
              value={profile.product_type}
              onChange={(e) => setProfile({ ...profile, product_type: e.target.value })}
              className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-text focus:border-primary focus:outline-none"
            />
          </div>
        </div>

        <fieldset className="space-y-2 rounded-lg border border-border bg-bg/50 p-4">
          <legend className="px-1 text-xs font-semibold uppercase tracking-wide text-muted">
            Applicability Flags
          </legend>
          {(
            [
              ['handles_personal_data', 'Processes personal data (DPDPA 2023)'],
              ['handles_payments', 'Processes payments / KYC (RBI)'],
              ['uses_cloud', 'Uses cloud / ICT systems (CERT-In)'],
              ['exports', 'Cross-border exports / trade (DGFT / FEMA)'],
            ] as const
          ).map(([key, label]) => (
            <label key={key} className="flex items-center gap-2.5 text-sm text-text">
              <input
                type="checkbox"
                checked={profile[key]}
                onChange={(e) => setProfile({ ...profile, [key]: e.target.checked })}
                className="h-4 w-4 rounded border-border bg-bg text-primary accent-primary"
              />
              <span>{label}</span>
            </label>
          ))}
        </fieldset>

        <button
          type="submit"
          disabled={saving}
          className="w-full rounded-lg bg-primary px-4 py-2.5 text-sm font-semibold text-bg transition hover:opacity-90 disabled:opacity-60"
        >
          {saving ? 'Starting session…' : 'Continue with Organisation Profile'}
        </button>
      </form>
    </section>
  );
}
