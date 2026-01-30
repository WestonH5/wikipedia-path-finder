# Wikipedia Chain Finder

## Goal
Web app that finds the shortest chain of Wikipedia articles between two given articles using bidirectional iterative deepening search.

## Stack
- **Frontend**: Single HTML file with embedded CSS and vanilla JS
- **Backend**: Python Flask

## Code Structure
- Separate concerns into: API route handlers, search algorithm logic, Wikipedia API interaction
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

## Style
- Keep code readable and minimal; no caching for v1, single-threaded is fine
- No over-engineering: simple loading indicator, clear error messages
- Error types: "Article not found", "API error", "No path found within depth limit", "Search timeout"
