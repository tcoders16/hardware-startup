'use client'

import Link from 'next/link'
import { KavachLockup } from './brand/KavachLockup'

const YEAR = new Date().getFullYear()

const PRODUCT_LINKS = [
  { label: 'Dashboard', href: '/' },
  { label: 'Alerts', href: '/' },
  { label: 'WhatsApp integration', href: '/' },
  { label: 'API docs', href: '/' },
  { label: 'Changelog', href: '/' },
] as const

const COMPANY_LINKS = [
  { label: 'About', href: '/' },
  { label: 'Blog', href: '/' },
  { label: 'Careers', href: '/' },
  { label: 'Contact', href: 'mailto:om@resso.ai' },
] as const

const SOCIALS = [
  {
    label: 'X',
    href: 'https://x.com',
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
        <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
      </svg>
    ),
  },
  {
    label: 'LinkedIn',
    href: 'https://linkedin.com',
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
        <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
      </svg>
    ),
  },
  {
    label: 'GitHub',
    href: 'https://github.com',
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
        <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12" />
      </svg>
    ),
  },
] as const

export function Footer() {
  return (
    <footer className="border-t border-hair bg-ink text-white">
      <div className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-10 md:gap-8">
          {/* Brand */}
          <div className="col-span-2 md:col-span-1">
            <KavachLockup size="sm" variant="dark" />
            <p className="text-[13px] text-white/50 leading-relaxed mt-4 max-w-[260px]">
              Predictive failure warnings for injection molding shops.
              We watch your machines 24/7 so you don&apos;t have to.
            </p>
          </div>

          {/* Product */}
          <nav aria-label="Product links">
            <h4 className="font-mono text-[10px] font-medium uppercase tracking-[0.18em] text-white/40 mb-4">
              Product
            </h4>
            <ul className="flex flex-col gap-2.5">
              {PRODUCT_LINKS.map((l) => (
                <li key={l.label}>
                  <Link
                    href={l.href}
                    className="text-[13px] text-white/60 hover:text-white transition-colors"
                  >
                    {l.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>

          {/* Company */}
          <nav aria-label="Company links">
            <h4 className="font-mono text-[10px] font-medium uppercase tracking-[0.18em] text-white/40 mb-4">
              Company
            </h4>
            <ul className="flex flex-col gap-2.5">
              {COMPANY_LINKS.map((l) => (
                <li key={l.label}>
                  <Link
                    href={l.href}
                    className="text-[13px] text-white/60 hover:text-white transition-colors"
                  >
                    {l.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>

          {/* Contact */}
          <div>
            <h4 className="font-mono text-[10px] font-medium uppercase tracking-[0.18em] text-white/40 mb-4">
              Contact
            </h4>
            <address className="not-italic flex flex-col gap-2.5">
              <a
                href="mailto:om@resso.ai"
                className="text-[13px] text-white/60 hover:text-white transition-colors"
              >
                om@resso.ai
              </a>
              <span className="text-[13px] text-white/60">Vatva GIDC, Ahmedabad</span>
              <span className="text-[13px] text-white/60">Gujarat, India</span>
            </address>

            <div className="flex items-center gap-3 mt-5">
              {SOCIALS.map((s) => (
                <a
                  key={s.label}
                  href={s.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={s.label}
                  className="w-8 h-8 rounded-md bg-white/[0.06] flex items-center justify-center text-white/50 hover:bg-white/[0.12] hover:text-white transition-colors"
                >
                  {s.icon}
                </a>
              ))}
            </div>
          </div>
        </div>

        {/* Bottom bar */}
        <div className="border-t border-white/[0.06] mt-10 pt-6">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
            <span className="font-mono text-[11px] text-white/30">
              &copy; {YEAR} Kavach. All rights reserved.
            </span>
            <div className="flex items-center gap-6">
              <Link
                href="/"
                className="font-mono text-[11px] text-white/30 hover:text-white/60 transition-colors"
              >
                Privacy
              </Link>
              <Link
                href="/"
                className="font-mono text-[11px] text-white/30 hover:text-white/60 transition-colors"
              >
                Terms
              </Link>
              <span className="font-mono text-[11px] text-white/30">
                Built in Gujarat
              </span>
            </div>
          </div>
        </div>
      </div>
    </footer>
  )
}
