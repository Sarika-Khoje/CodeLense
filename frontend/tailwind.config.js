<<<<<<< HEAD

=======
>>>>>>> 287d530 (latest)
/** @type {import('tailwindcss').Config} */
import typography from "@tailwindcss/typography";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F7F7F5",
        panel: "#FFFFFF",
        ink: "#1C2333",
        muted: "#6B7280",
        border: "#E4E4E0",
        action: "#4C4FE0",
        "action-hover": "#3D3FC7",
        cite: "#B5760A",
        "cite-bg": "#FBF1DF",

        // Dark-mode counterparts (referenced via dark: variants in
        // components rather than swapped at the token level, so both
        // palettes stay explicit and easy to audit).
<<<<<<< HEAD

=======
>>>>>>> 287d530 (latest)
        "paper-dark": "#14161C",
        "panel-dark": "#1B1E27",
        "ink-dark": "#E7E8EC",
        "muted-dark": "#8B92A3",
        "border-dark": "#2B2F3B",
        "cite-dark": "#E8B04B",
        "cite-bg-dark": "#2A2413",
      },
      fontFamily: {
        sans: ["'IBM Plex Sans'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [typography],
};
<<<<<<< HEAD






//npx tailwindcss init -p
=======
>>>>>>> 287d530 (latest)
