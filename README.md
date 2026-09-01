# LoL Draft Assistant

A local tool that watches your League of Legends champ select live and:

1. **While drafting** - suggests a champion for your assigned role, scored using
   both teams' picks/bans so far (role fit, damage-type balance, missing
   frontline/engage, known lane counters, team synergies, and current patch
   strength).
2. **Once you lock in** - shows an item build, rune page, skill order, and
   summoner spells, adjusted to the *full* enemy composition (e.g. "they're
   AD-heavy, prioritize armor" or "they have two healers, build anti-heal").

It runs as a script on your own PC alongside the game - nothing is sent
anywhere except to Riot's public Data Dragon CDN (for champion data) and your
own local League Client.

**Two ways to use it, sharing the same underlying engine:**
- **Terminal CLI** (`main.py`) - prints straight into your terminal.
- **Desktop GUI** (`desktop_app.py`) - a small native window with a React
  frontend, showing the same picks/comp/build info visually.

Both read from `src/draft_engine.py`, so pick logic, build logic, and data
files are identical between them - the GUI is not a separate reimplementation.

## Setup (CLI)

1. Install Python 3.9+.
2. From this folder:
   ```
   pip install -r requirements.txt
   ```
3. Run it:
   ```
   python main.py
   ```
4. Leave the terminal window open, then open League of Legends and queue up.
   The assistant will connect automatically once the client is running, and
   will print draft info as picks/bans happen. When it's your turn to pick,
   it prints ranked suggestions. Once you lock your champion, it prints your
   build.

Want to see what it looks like before playing? Run:
```
python main.py --demo
```
This walks through a fake draft using real champion data (still needs
internet to pull the current roster from Data Dragon, but no League Client
required) so you can confirm the install works.

Works on Windows and macOS (anywhere `psutil` can see the `LeagueClientUx`
process). It does **not** need an API key and doesn't touch your account -
it only reads local data your own client already has.

## Setup (Desktop GUI)

The GUI is a React frontend (built with Vite) served locally and shown in a
native window via `pywebview` - no Electron, no separate browser tab.

1. Install the Python dependencies (same as above): `pip install -r requirements.txt`
2. Build the frontend once (and again any time you change files in `frontend/src`):
   ```
   cd frontend
   npm install
   npm run build
   cd ..
   ```
3. Run the desktop app:
   ```
   python desktop_app.py
   ```
   This starts the local API server and opens a window pointed at it. Same
   live behavior as the CLI - open League, queue up, watch the window update.

**Iterating on the UI:** for hot-reload while you tweak `frontend/src`, run
the API and the Vite dev server separately instead of the packaged window:
```
python api_server.py        # terminal 1 - backend on http://127.0.0.1:8756
cd frontend && npm run dev  # terminal 2 - frontend on http://localhost:5173
```
Then open `http://localhost:5173` in a regular browser tab. It talks to the
same backend, so this is the fast path for UI changes; only rebuild + use
`desktop_app.py` when you want the actual native window.

## How it works

- **`src/lcu_connector.py`** finds the League Client's local API port and
  auth token by reading them off the running `LeagueClientUx` process, then
  polls `/lol-gameflow/v1/gameflow-phase` and `/lol-champ-select/v1/session`.
- **`src/data_dragon.py`** pulls the current champion roster from Riot's
  public Data Dragon CDN (no key needed) and caches it locally for 12 hours,
  so the champion list is always current automatically.
- **`src/composition_analysis.py`** scores team shape (damage-type balance,
  frontline presence, engage/peel) using Data Dragon tags plus a small
  curated file - this part works for **every** champion in the game.
- **`src/pick_advisor.py`** combines that with curated lane counters,
  synergy combos, and a current-patch tier snapshot to rank pick candidates,
  filtered to your assigned role and excluding anything picked/banned.
- **`src/build_advisor.py`** returns a curated build for champions in the
  seed set, or a generic class-based template otherwise, then layers on
  live situational adjustments from the actual enemy comp (armor vs. magic
  resist lean, anti-heal, defensive items vs. heavy engage, etc.) - this
  adjustment layer works for any champion.
- **`src/draft_engine.py`** is the shared core: it owns the LCU connection,
  champion data, and both advisors, and turns one `poll()` call into an
  `EngineSnapshot` - the single source of truth both the CLI and GUI render.
- **`main.py`** (CLI) calls `engine.poll()` in a loop and prints the result
  with `src/display.py` (rich terminal formatting).
- **`api_server.py`** (GUI backend) calls `engine.poll()` on a timer in a
  background thread and exposes the latest snapshot as JSON via
  `GET /api/status`, for the React frontend to poll.
- **`frontend/`** is the Vite + React UI: `App.jsx` polls `/api/status` every
  second and renders `TeamComparison`, `PickSuggestions`, and `BuildAdvice`
  depending on the current phase.
- **`desktop_app.py`** starts `api_server.py`'s FastAPI app, mounts the built
  frontend as static files on the same port, and opens it in a native window
  with `pywebview`.

## Data files (and how to extend them)

Everything under `data/` is a plain JSON file you (or I, in a follow-up
conversation) can edit directly:

| File | What it holds | How stale it gets |
|---|---|---|
| `champion_meta.json` | Roles + damage type per champion | Rarely - only needs an update when a new champion launches |
| `meta_tiers.json` | Current patch's standout/weak picks per role | Every patch (~every 2 weeks) |
| `matchups.json` | Curated lane counters + synergy combos | Rarely - kit interactions are stable |
| `champion_builds.json` | Curated item/rune/skill-order builds | Every few patches, or on item reworks |

**Coverage is intentionally a seed set, not exhaustive.** `champion_meta.json`
covers the full roster (so role filtering and damage-balance scoring work
everywhere), but `matchups.json` and `champion_builds.json` only cover a few
dozen popular/current-meta champions to start. Anything outside that set
still works - it just falls back to the generic heuristics/templates instead
of hand-curated notes. The easiest way to grow coverage is to paste more
entries in the same JSON shape (or ask me to generate a batch for specific
champions/roles).

## Known limitations

- Enemy champion picks are only visible once *they* lock in, same as in the
  client - suggestions during ban phase are based on what's actually known
  at that moment, not a guess at hidden hovers.
- `meta_tiers.json` is a snapshot from patch 26.17 (Aug 2026). It's used as a
  small nudge in scoring, not a hard rule, but you'll want to refresh it
  periodically for accuracy.
- This targets standard Summoner's Rift draft/ranked. It hasn't been tuned
  for ARAM, Arena, or the separate "League Classic" mode, which has its own
  item/rune system.
- If League is installed in a way `psutil` can't see the process (rare,
  e.g. some sandboxed setups), the connector won't find it - let me know
  and I can add a lockfile-file fallback path instead of process inspection.
- The GUI has no champion portrait images yet (text-only) - kept it that way
  to avoid an extra Data Dragon image-asset dependency for v1. Easy to add
  later if wanted.
- `desktop_app.py` needs `frontend/dist` to exist (i.e. you've run `npm run
  build` at least once) - it'll tell you clearly if it's missing rather than
  opening a blank window.

## Project layout

```
lol-draft-assistant/
├── main.py                      # CLI entry point
├── api_server.py                # GUI backend (FastAPI, serves /api/status)
├── desktop_app.py                # GUI entry point (pywebview native window)
├── requirements.txt
├── src/
│   ├── lcu_connector.py         # League Client API connection
│   ├── data_dragon.py           # live champion data + caching
│   ├── models.py                 # shared dataclasses
│   ├── composition_analysis.py  # team-shape scoring (works for any champ)
│   ├── pick_advisor.py          # ranked pick suggestions
│   ├── build_advisor.py         # build/runes/skill order + situational notes
│   ├── draft_engine.py          # shared engine - core of both CLI and GUI
│   └── display.py                # terminal rendering (rich) - CLI only
├── frontend/                     # React (Vite) GUI
│   ├── src/
│   │   ├── App.jsx               # polls the backend, top-level layout
│   │   └── components/           # StatusBar, TeamComparison, PickSuggestions, BuildAdvice, WaitingState
│   └── dist/                     # built static output (created by `npm run build`)
├── data/                          # curated JSON - see table above
└── tests/                         # offline tests, no network/client needed
```

## Running the tests

```
python tests/test_engine.py         # scoring engine (fixture data)
python tests/test_lcu_parsing.py    # LCU session parsing (mocked payload)
python tests/test_api_server.py     # GUI backend HTTP layer (fake engine)
```

All three run against fixture data and mocked payloads, so they work without
League installed or any network access - useful if you extend the data
files or scoring logic and want to sanity-check before playing. There's no
frontend test suite yet; `npm run build` and `npm run lint` in `frontend/`
are the current safety net for the React code.

## Troubleshooting

- **"Waiting for the League Client to start" never goes away** - make sure
  the League client itself (not just the game) is open and you've reached
  at least the main menu. On some setups `psutil` needs the script run from
  a normal (non-restricted) terminal to see other processes.
- **Suggestions look thin / no reasons listed** - that's expected for
  champions outside the curated `matchups.json`/`meta_tiers.json` seed set.
  Role fit and damage-balance scoring still apply; only the counter/synergy/
  tier bonuses are limited to curated champions. Extend the data files to
  grow coverage.
- **Build shows "no curated build... using a generic class template"** -
  same idea: that champion isn't in `champion_builds.json` yet. The
  situational adjustments (armor vs. MR, anti-heal, etc.) still apply on
  top of the generic template.
- **GUI window says "Can't reach the local backend"** - the API server
  isn't running. `desktop_app.py` starts it for you automatically; if
  you're running `api_server.py` and the frontend separately for dev, make
  sure `python api_server.py` is actually running in its own terminal.
- **`desktop_app.py` exits immediately with a message about `frontend/dist`** -
  you need to build the frontend once first: `cd frontend && npm install && npm run build`.
- **GUI shows stale data / doesn't update** - the frontend polls every
  second; if it looks frozen, check the terminal running `api_server.py` (or
  `desktop_app.py`) for errors - most likely the League Client connection
  was lost and it's waiting to reconnect, same as the CLI would.
