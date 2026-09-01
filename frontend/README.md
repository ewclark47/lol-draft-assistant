# LoL Draft Assistant - frontend

React (Vite) UI for the desktop GUI. See the main [../README.md](../README.md)
for full setup instructions - this file just covers frontend-specific dev notes.

## Dev commands

```
npm install     # once
npm run dev     # hot-reload dev server on http://localhost:5173 (needs api_server.py running separately)
npm run build   # production build to dist/, used by desktop_app.py
npm run lint    # oxlint
```

## Structure

- `src/App.jsx` - polls `GET http://127.0.0.1:8756/api/status` every second and
  routes to the right view based on the current draft phase.
- `src/components/` - `StatusBar`, `TeamComparison`, `PickSuggestions`,
  `BuildAdvice`, `WaitingState`. Each is presentational - all polling and
  phase logic lives in `App.jsx`.
- `src/index.css` - design tokens (CSS custom properties) plus all component
  styles. No CSS framework/modules - one stylesheet, organized by section.

The API base URL and poll interval are constants at the top of `App.jsx` if
you need to change them.
