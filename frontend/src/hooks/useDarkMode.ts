import { useEffect, useState } from "react";

const STORAGE_KEY = "codelense-theme";

function getInitialTheme(): boolean {
  const stored = localStorage.getItem(STORAGE_KEY);
  if (stored) return stored === "dark";
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
}

/** Applies/removes the `dark` class on <html> (Tailwind's class-based dark
 * mode) and persists the choice. A real localStorage call is fine here --
 * this is a normal Vite app running in the user's own browser, not a
 * sandboxed Claude artifact. */
export function useDarkMode(): [boolean, () => void] {
  const [isDark, setIsDark] = useState(getInitialTheme);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark);
    localStorage.setItem(STORAGE_KEY, isDark ? "dark" : "light");
  }, [isDark]);

  return [isDark, () => setIsDark((d) => !d)];
}
