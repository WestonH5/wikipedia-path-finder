# Wikipedia Chain Finder - Implementation Plan (v2 with Caching)

---

## Phase 1: Project Scaffolding & Flask Skeleton ✅ DONE

### Steps
1. Set up project directory structure:
   - `app.py` — Flask entry point and route handlers
   - `wiki_api.py` — Wikipedia API interaction module
   - `search.py` — Search algorithm logic
   - `static/index.html` — Frontend (single HTML file with embedded CSS/JS)
2. Install Flask (`pip install flask`)
3. In `app.py`, create a minimal Flask app that:
   - Serves `static/index.html` at `/`
   - Defines `POST /api/find-path` returning a hardcoded stub response
4. Create a bare `index.html` with a heading

### Tests Before Moving On
- [x] `flask run` starts without errors
- [x] `GET /` serves the HTML page
- [x] `curl -X POST http://localhost:5000/api/find-path -H "Content-Type: application/json" -d '{"start":"A","end":"B"}'` returns the stub JSON response with correct structure (`success`, `path`, `explored_nodes`)

---

## Phase 2: Wikipedia API Module ✅ DONE

### Steps
1. In `wiki_api.py`, implement `get_outgoing_links(title)`:
   - Call Wikimedia API action=query with prop=links, handling continuation (plcontinue)
   - Handle rate limiting (retry with backoff)
   - Filter to namespace 0 (main) only
   - Strip section anchors (`Article#Section` → `Article`)
   - Deduplicate resulting titles
   - Return a list of article titles
2. Implement `get_backlinks(title)`:
   - Call Wikimedia API action=query with list=backlinks
   - Handle continuation (blcontinue)
   - Handle rate limiting (retry with backoff)
   - Filter to namespace 0
   - Strip section anchors
   - Deduplicate resulting titles
   - Return a list of article titles
3. Implement `article_exists(title)`:
   - Query the API and confirm the article resolves (not missing/invalid)
   - Return bool

### Tests Before Moving On
- [x] `get_outgoing_links("Python (programming language)")` returns a non-empty list of titles, none containing namespace prefixes (Wikipedia:, Help:, etc.)
- [x] `get_backlinks("Python (programming language)")` returns a non-empty list of main-namespace titles
- [x] `article_exists("Python (programming language)")` returns `True`
- [x] `article_exists("Xyzzy_nonexistent_page_12345")` returns `False`
- [x] No titles in results contain `#` anchors

---

## Phase 3: Search Algorithm ✅ DONE

### Steps
1. In `search.py`, implement bidirectional iterative deepening search:
   - Accept `start` and `end` titles, plus the wiki_api functions as dependencies
   - Maintain separate explored sets and parent-pointer dicts for forward and backward directions
   - For each depth level (1 through 3): expand forward frontier, check for meeting point, then expand backward frontier, check for meeting point
   - Track `explored_nodes` count
2. Implement path reconstruction:
   - On meeting point, trace parent pointers back to start and forward to end
   - Combine and return the full ordered path
3. Add search limits:
   - Max depth 3 per direction (maximum 7-article chain)
   - 60-second timeout (check elapsed time before each depth expansion)
4. Return appropriate failure reasons when limits are hit, including `explored_nodes` count in all failure responses where a search was attempted

### Tests Before Moving On
- [x] Searching with `start == end` returns a path of length 1 (`[start]`)
- [x] Searching between two directly linked articles (e.g., "Python (programming language)" → "Guido van Rossum") returns a short path
- [x] `explored_nodes` count is > 0 in all results
- [x] Path reconstruction is correct: first element is start, last element is end, and each consecutive pair has a real Wikipedia link between them
- [x] Searching with a nonexistent start article returns `{"success": false, "reason": "Article not found"}`
- [x] The search respects the depth limit and returns "No path found within depth limit" if exceeded

---

## Phase 4: Wire Up the API Endpoint ✅ DONE

### Steps
1. In `app.py`, replace the stub `/api/find-path` handler with real logic:
   - Parse `start` and `end` from request JSON
   - Validate that both articles exist (return "Article not found" if not)
   - Call the search function from `search.py`
   - Return the result as JSON matching the spec's response schema
2. Add error handling:
   - Catch Wikipedia API failures (including rate limiting) → return `"reason": "API error"`
   - Catch timeout → return `"reason": "Search timeout"` with `explored_nodes`
   - Return `explored_nodes` in all failure responses where a search was attempted ("No path found within depth limit", "Search timeout")
   - Catch missing/bad request body → return 400

### Tests Before Moving On
- [x] `POST /api/find-path` with valid articles returns `{"success": true, "path": [...], "explored_nodes": N}`
- [x] Request with a nonexistent article returns `{"success": false, "reason": "Article not found"}`
- [x] Request with missing fields returns an error
- [x] Response content-type is `application/json`

---

## Phase 5: Database Caching Layer

### Steps
1. Create `db.py` — SQLite database operations module:
   - `init_db()`: Create `wiki_cache.db` with `page_links` and `fetched_pages` tables plus indexes if they don't exist
   - `is_outgoing_fetched(page)`: Check if outgoing links are cached for a page
   - `is_incoming_fetched(page)`: Check if incoming links are cached for a page
   - `get_cached_outgoing(page)`: Return cached outgoing links from `page_links` where `source_page = page`
   - `get_cached_incoming(page)`: Return cached incoming links from `page_links` where `target_page = page`
   - `store_outgoing(page, links)`: Insert links into `page_links` and mark `outgoing_fetched = 1` in `fetched_pages`
   - `store_incoming(page, links)`: Insert backlinks into `page_links` and mark `incoming_fetched = 1` in `fetched_pages`
2. Use `INSERT OR IGNORE` for `page_links` and `INSERT OR REPLACE` for `fetched_pages` (preserving existing boolean flags)
3. Handle SQLite errors gracefully — log and fall back to API-only mode

### Tests Before Moving On
- [ ] `init_db()` creates the database file and tables on first call
- [ ] `store_outgoing("Test", ["A", "B"])` followed by `is_outgoing_fetched("Test")` returns `True`
- [ ] `get_cached_outgoing("Test")` returns `["A", "B"]`
- [ ] `store_incoming("Test", ["X", "Y"])` followed by `get_cached_incoming("Test")` returns `["X", "Y"]`
- [ ] Duplicate inserts via `INSERT OR IGNORE` don't raise errors
- [ ] Database survives across app restarts (persistence check)

---

## Phase 6: Integrate Cache with Wiki API and Search

### Steps
1. Update `wiki_api.py` (or create wrapper functions) to check cache before calling Wikipedia API:
   - `get_outgoing_links_cached(title)`: Check cache → if miss, fetch from API → store in cache → return
   - `get_backlinks_cached(title)`: Check cache → if miss, fetch from API → store in cache → return
2. Update `search.py` to use the cached versions of link-fetching functions
3. Call `init_db()` on app startup in `app.py`
4. Handle database errors: if SQLite fails, log warning and continue with direct API calls

### Tests Before Moving On
- [ ] First search for a pair fetches from API and populates cache
- [ ] Second search for the same pair uses cached data (no API calls — verify by checking logs or timing)
- [ ] Search still works correctly with cached data (same results as uncached)
- [ ] If database is deleted mid-run, search falls back to API without crashing

---

## Phase 7: Frontend with Loading Indicator

### Steps
1. In `index.html`, build the UI:
   - Two text inputs (start and end article titles)
   - Submit button
   - Rotating circle loading indicator (CSS-animated, centered on page, hidden by default)
   - Results area (hidden by default)
   - Error message area
2. Add JavaScript:
   - On submit, send `POST /api/find-path` with JSON body
   - Show rotating circle loading indicator, disable button during request
   - On success: render path as an ordered list of clickable links (`https://en.wikipedia.org/wiki/Title`), show explored nodes count
   - On failure: display the error reason clearly
   - Hide loading indicator when results or errors are displayed
3. Add CSS:
   - Clean, minimal styling
   - CSS-animated rotating circle (border-based spinner)
   - Distinct styling for error messages vs success results

### Tests Before Moving On
- [ ] Page loads and displays both inputs and the submit button
- [ ] Submitting a search shows the rotating circle loading indicator centered on page
- [ ] Loading indicator disappears when results appear
- [ ] A successful search displays the path as clickable Wikipedia links
- [ ] The explored nodes count is displayed
- [ ] A failed search (e.g., nonexistent article) displays the error reason
- [ ] Each link in the results opens the correct Wikipedia article

---

## Phase 8: End-to-End Validation

### Steps
1. Run the full app and test several real searches:
   - Short path: two articles known to be directly linked
   - Medium path: articles 2-3 hops apart
   - Error case: nonexistent article title
   - Same start and end article
2. Verify caching is working:
   - Run same search twice, confirm second is faster
   - Check `wiki_cache.db` has populated tables
3. Verify response times are reasonable (under 60s for common queries)
4. Confirm all response JSON matches the spec schema exactly

### Tests Before Moving On
- [ ] At least 3 successful end-to-end searches return valid, verifiable paths
- [ ] Repeated searches are faster due to caching
- [ ] `wiki_cache.db` contains data after searches
- [ ] Error cases return the correct reason strings from the spec
- [ ] No unhandled exceptions or server crashes during any test
- [ ] Frontend correctly renders all success and error states with rotating loading indicator
