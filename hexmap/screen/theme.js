// The theme in the screen (12.02 on; 12.13 adds the light themes): every role of
// hexmap/themes.py as a CSS variable, --hx-<role>. Everything the screen draws takes its
// colors from these, so a new theme recolors everything at once.

export function applyTheme(theme) {
  if (!theme || !theme.colors) return;
  const root = document.documentElement.style;
  for (const [role, color] of Object.entries(theme.colors)) {
    root.setProperty(`--hx-${role.replace(/_/g, "-")}`, color);
  }
  document.documentElement.dataset.theme = theme.id;
  // Light or dark: the few things drawn by the browser itself (scrollbars, the text
  // boxes' own parts) follow too.
  document.documentElement.style.colorScheme = theme.light ? "light" : "dark";
}
