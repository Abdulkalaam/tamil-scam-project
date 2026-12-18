/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', '"Noto Sans Tamil"', "system-ui", "sans-serif"],
        tamil: ['"Noto Sans Tamil"', '"Inter"', "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        cyber: {
          bg: "#070B14",
          surface: "#0D1322",
          panel: "#131C31",
          border: "#1E293B",
          accent: "#22D3EE",
        },
      },
    },
  },
  plugins: [],
};
