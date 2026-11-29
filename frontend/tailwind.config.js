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
        surface: '#0A0A0D',
        surfaceHover: '#14141A',
        border: '#24242E',
        primary: '#FF7A1A',
        accent: '#E63C2F',
        text: '#F4F4F8',
        muted: '#A1A1B5',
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
