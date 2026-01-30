# Wikipedia Chain Finder

## Goal
Web app that finds the shortest chain of Wikipedia articles between two given articles using bidirectional iterative deepening search with SQLite caching for improved performance.

## Stack
- **Frontend**: Single HTML file with embedded CSS and vanilla JS
- **Backend**: Python Flask
- **Database**: SQLite (`wiki_cache.db`) for caching page links

## Code Structure
- `app.py` — Flask entry point and route handlers
- `wiki_api.py` — Wikipedia API interaction module
- `search.py` — Search algorithm logic
- `db.py` — SQLite database operations (caching layer)
- `static/index.html` — Frontend (single HTML file with embedded CSS/JS)
- Frontend sends `POST /api/find-path` with `{ "start": "...", "end": "..." }`
- Response includes `success`, `path` (list of titles), and `explored_nodes`

## Search Algorithm
- Bidirectional iterative deepening: forward from start, backward from end
- Both directions increment depth synchronously; forward completes each depth level first
- Detect meeting points by checking overlap between explored sets
- Reconstruct path via parent pointers from both directions
- Max depth: 3 per direction (max 7-article chain), 60-second timeout

## Wikipedia API
- Forward: fetch outgoing links; Backward: fetch backlinks
- Filter to main namespace only (exclude Wikipedia:, Help:, Talk:, File:, Category:, Template:, Special:, etc.)
- Strip section anchors (`Article#Section` -> `Article`)
- Let Wikipedia API handle title normalization
- Only called when page is not in database cache

## Database Caching
- **`page_links`** table: stores link relationships (source_page → target_page), queried bidirectionally
- **`fetched_pages`** table: tracks which pages have had outgoing/incoming links fully fetched
- Forward search: check `outgoing_fetched` flag → if cached, query `page_links` by `source_page`; if not, fetch from API and store
- Backward search: check `incoming_fetched` flag → if cached, query `page_links` by `target_page`; if not, fetch from API and store
- Use `INSERT OR IGNORE` for `page_links`, `INSERT OR REPLACE` for `fetched_pages`
- No cache expiration in v2 — cache persists indefinitely
- On database errors, log and fall back to API-only mode

## Frontend
- Rotating circle CSS-animated loading indicator centered on page during search
- Results displayed as clickable Wikipedia links with explored nodes count
- Clear error messages for failure cases

## Style
- Keep code readable and minimal; single-threaded is fine
- Error types: "Article not found", "API error", "No path found within depth limit", "Search timeout"
- Database errors: handle gracefully, continue with API-only fallback
