import React from 'react'

export function BrandMark({ size = 28, className = '' }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <rect width="64" height="64" rx="16" fill="var(--accent)" />
      <path
        d="M18 17C18 14.79 19.79 13 22 13H35L46 24V47C46 49.21 44.21 51 42 51H22C19.79 51 18 49.21 18 47V17Z"
        fill="var(--bg)"
        fillOpacity="0.96"
      />
      <path d="M35 13V21C35 22.66 36.34 24 38 24H46L35 13Z" fill="var(--accent-soft)" />
      <path d="M24 31H40" stroke="var(--accent)" strokeWidth="2.8" strokeLinecap="round" />
      <path d="M24 37H35" stroke="var(--accent)" strokeWidth="2.8" strokeLinecap="round" strokeOpacity="0.7" />
      <path d="M24 43H33" stroke="var(--accent)" strokeWidth="2.8" strokeLinecap="round" strokeOpacity="0.45" />
      <circle cx="40" cy="43" r="3" fill="var(--accent)" />
    </svg>
  )
}

export default function BrandLogo({ size = 28, subtitle }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <BrandMark size={size} />
      <div className="leading-tight">
        <div className="font-display text-lg tracking-tight text-atelier-text leading-none">
          DocuMind <span className="font-sans text-xs font-semibold text-atelier-accent ml-0.5">AI</span>
        </div>
        {subtitle && (
          <div className="text-[10px] font-medium text-atelier-subtle tracking-wide mt-0.5">
            {subtitle}
          </div>
        )}
      </div>
    </div>
  )
}
