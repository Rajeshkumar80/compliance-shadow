/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#000000',
        surface: '#000000',
        surfaceHover: '#0F0F12',
        border: '#1E1E24',
        primary: '#FF7A1A',
        accent: '#E63C2F',
        text: '#FFFFFF',
        muted: '#A1A1AA',
        sev: {
          critical: '#E63C2F',
          high: '#FF7A1A',
          medium: '#F59E0B',
          low: '#10B981',
        },
      },
    },
  },
  plugins: [],
};
