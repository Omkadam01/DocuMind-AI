export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        atelier: {
          bg: 'var(--bg)',
          surface: 'var(--surface)',
          elevated: 'var(--surface-elevated)',
          border: 'var(--border)',
          'border-strong': 'var(--border-strong)',
          text: 'var(--text)',
          muted: 'var(--text-muted)',
          subtle: 'var(--text-subtle)',
          accent: 'var(--accent)',
          'accent-hover': 'var(--accent-hover)',
          'accent-soft': 'var(--accent-soft)',
          'accent-fg': 'var(--accent-fg)',
          amber: 'var(--amber)',
          'amber-soft': 'var(--amber-soft)',
          danger: 'var(--danger)',
        },
      },
      fontFamily: {
        display: ['"Instrument Serif"', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        atelier: '0 1px 2px rgba(15, 23, 28, 0.04), 0 8px 24px rgba(15, 23, 28, 0.06)',
        'atelier-sm': '0 1px 2px rgba(15, 23, 28, 0.05)',
      },
    },
  },
  plugins: [],
}
