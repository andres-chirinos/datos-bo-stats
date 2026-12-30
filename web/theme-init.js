/* Initialize persisted color-scheme preference before first paint (strict CSP compliant). */
try {
  const savedScheme = localStorage.getItem("color-scheme");
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.content = savedScheme === "dark" || savedScheme === "light" ? savedScheme : "light dark";
  }
} catch {}
