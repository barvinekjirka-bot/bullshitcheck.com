/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      borderRadius: {
        xl: "16px",
        lg: "12px",
      },
      colors: {
        base: {
          900: "#0B0D10",
          800: "#14161B",
          700: "#1C1F26",
          600: "#2A2F3A",
          500: "#3A4252",
          400: "#647089",
          300: "#9AA3B2",
          200: "#CBD1DB",
          100: "#E8ECF2",
          50: "#F7F9FC",
        },
        accent: {
          500: "#2DD4BF",
          600: "#14B8A6",
          700: "#0F766E",
        },
        amber: {
          500: "#FBBF24",
          600: "#F59E0B",
        },
        rose: {
          500: "#FB7185",
          600: "#F43F5E",
        },
      },
      boxShadow: {
        soft: "0 10px 30px rgba(15, 23, 42, 0.08)",
        glow: "0 0 0 1px rgba(45, 212, 191, 0.3), 0 12px 32px rgba(45, 212, 191, 0.25)",
      },
      fontFamily: {
        sans: ["Space Grotesk", "ui-sans-serif", "system-ui"],
        mono: ["IBM Plex Mono", "ui-monospace", "SFMono-Regular"],
      },
    },
  },
  plugins: [],
};
