# Wikipedia Chain Finder - Implementation Plan

---

## Phase 1: Project Scaffolding & Flask Skeleton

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
- [ ] `flask run` starts without errors
- [ ] `GET /` serves the HTML page
- [ ] `curl -X POST http://localhost:5000/api/find-path -H "Content-Type: application/json" -d '{"start":"A","end":"B"}'` returns the stub JSON response with correct structure (`success`, `path`, `explored_nodes`)

---

## Phase 2: Wikipedia API Module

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
- [ ] `get_outgoing_links("Python (programming language)")` returns a non-empty list of titles, none containing namespace prefixes (Wikipedia:, Help:, etc.)
- [ ] `get_backlinks("Python (programming language)")` returns a non-empty list of main-namespace titles
- [ ] `article_exists("Python (programming language)")` returns `True`
- [ ] `article_exists("Xyzzy_nonexistent_page_12345")` returns `False`
- [ ] No titles in results contain `#` anchors

---

## Phase 3: Search Algorithm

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
- [ ] Searching with `start == end` returns a path of length 1 (`[start]`)
- [ ] Searching between two directly linked articles (e.g., "Python (programming language)" → "Guido van Rossum") returns a short path
- [ ] `explored_nodes` count is > 0 in all results
- [ ] Path reconstruction is correct: first element is start, last element is end, and each consecutive pair has a real Wikipedia link between them
- [ ] Searching with a nonexistent start article returns `{"success": false, "reason": "Article not found"}`
- [ ] The search respects the depth limit and returns "No path found within depth limit" if exceeded

---

## Phase 4: Wire Up the API Endpoint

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
- [ ] `POST /api/find-path` with valid articles returns `{"success": true, "path": [...], "explored_nodes": N}`
- [ ] Request with a nonexistent article returns `{"success": false, "reason": "Article not found"}`
- [ ] Request with missing fields returns an error
- [ ] Response content-type is `application/json`

---

## Phase 5: Frontend

### Steps
1. In `index.html`, build the UI:
   - Two text inputs (start and end article titles)
   - Submit button
   - Results area (hidden by default)
   - Loading indicator (hidden by default)
   - Error message area
2. Add JavaScript:
   - On submit, send `POST /api/find-path` with JSON body
   - Show loading indicator, disable button during request
   - On success: render path as an ordered list of clickable links (`https://en.wikipedia.org/wiki/Title`), show explored nodes count
   - On failure: display the error reason clearly
3. Add CSS:
   - Clean, minimal styling
   - Visible loading state
   - Distinct styling for error messages vs success results

### Tests Before Moving On
- [ ] Page loads and displays both inputs and the submit button
- [ ] Submitting a search shows the loading indicator
- [ ] A successful search displays the path as clickable Wikipedia links
- [ ] The explored nodes count is displayed
- [ ] A failed search (e.g., nonexistent article) displays the error reason
- [ ] Each link in the results opens the correct Wikipedia article

---

## Phase 6: End-to-End Validation

### Steps
1. Run the full app and test several real searches:
   - Short path: two articles known to be directly linked
   - Medium path: articles 2-3 hops apart
   - Error case: nonexistent article title
   - Same start and end article
2. Verify response times are reasonable (under 60s for common queries)
3. Confirm all response JSON matches the spec schema exactly

### Tests Before Moving On
- [ ] At least 3 successful end-to-end searches return valid, verifiable paths
- [ ] Error cases return the correct reason strings from the spec
- [ ] No unhandled exceptions or server crashes during any test
- [ ] Frontend correctly renders all success and error states
