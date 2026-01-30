# Wikipedia Chain Finder - Project Specification (v2 with Caching)

## Overview
Build a web application that finds the shortest chain of Wikipedia articles connecting two given articles using bidirectional iterative deepening search with database caching for improved performance.

## Technology Stack
- **Frontend**: HTML, CSS, Vanilla JavaScript
- **Backend**: Python Flask
- **Database**: SQLite for caching page links
- **API**: Wikimedia API for retrieving article links

## Frontend Requirements

### User Interface
- Two input boxes for start and end article titles
- Submit button to initiate search
- Rotating circle loading indicator in the middle of the page while search is running
- Results display area showing:
  - The path as a list of clickable Wikipedia article links
  - "Explored X nodes" statistic
  - Clear error messages when search fails

### Frontend Behavior
- Send POST request to backend API with start and end article titles
- Display rotating circle loading indicator during search
- Render results or error messages based on API response
- Make article titles in results clickable links to Wikipedia

### Loading Indicator
- CSS-animated rotating circle positioned in center of page
- Visible only during active search
- Hidden when results or errors are displayed

## Backend Requirements

### API Endpoint
```
POST /api/find-path

Request Body:
{
  "start": "Article Title",
  "end": "Article Title"
}

Success Response (200):
{
  "success": true,
  "path": ["Article1", "Article2", "Article3"],
  "explored_nodes": 1234
}

Failure Response (200):
{
  "success": false,
  "reason": "No path found within depth limit" | "Article not found" | "API error" | "Search timeout",
  "explored_nodes": 1234  // optional, include if search was attempted
}
```

### Database Schema

**SQLite Database File:** `wiki_cache.db` in Flask app directory

**Schema:**
```sql
CREATE TABLE page_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_page TEXT NOT NULL,
    target_page TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_page, target_page)
);

CREATE TABLE fetched_pages (
    page_name TEXT PRIMARY KEY,
    outgoing_fetched BOOLEAN DEFAULT 0,
    incoming_fetched BOOLEAN DEFAULT 0,
    last_fetched TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_source ON page_links(source_page);
CREATE INDEX idx_target ON page_links(target_page);
```

**Schema Notes:**
- `page_links`: Stores all link relationships (A→B). Queried bidirectionally for both forward and backward searches.
- `fetched_pages`: Tracks which pages have had their outgoing/incoming links fully fetched from Wikipedia API.
- Indexes on source_page and target_page enable fast lookups in both directions.

### Database Initialization
- Create database and tables on first run if `wiki_cache.db` doesn't exist
- Use SQLite connection with appropriate error handling

### Caching Logic

**Forward Search (Outgoing Links):**
1. Query `fetched_pages` to check if `outgoing_fetched = 1` for the page
2. If cached:
   - Query `page_links` for all rows where `source_page = <page>`
   - Return `target_page` values as the links
3. If not cached:
   - Fetch outgoing links from Wikipedia API
   - Insert all links into `page_links` table: `INSERT OR IGNORE INTO page_links (source_page, target_page) VALUES (?, ?)`
   - Update `fetched_pages` to set `outgoing_fetched = 1` for this page
   - Return the fetched links

**Backward Search (Incoming Links/Backlinks):**
1. Query `fetched_pages` to check if `incoming_fetched = 1` for the page
2. If cached:
   - Query `page_links` for all rows where `target_page = <page>`
   - Return `source_page` values as the backlinks
3. If not cached:
   - Fetch backlinks from Wikipedia API
   - Insert all backlinks into `page_links` table: `INSERT OR IGNORE INTO page_links (source_page, target_page) VALUES (?, ?)`
   - Update `fetched_pages` to set `incoming_fetched = 1` for this page
   - Return the fetched backlinks

**Database Update Logic:**
- Use `INSERT OR IGNORE` for `page_links` to avoid duplicate entries
- Use `INSERT OR REPLACE` for `fetched_pages`, preserving existing boolean flags when updating

### Search Algorithm: Bidirectional Iterative Deepening

**Core Approach:**
- Run two iterative deepening searches simultaneously: one forward from start, one backward from end
- Both directions increment depth synchronously (both complete depth 1, then both complete depth 2, etc.)
- At each depth level, complete forward search first, then backward search
- Check for meeting point after expanding each frontier
- Use database cache when available, fall back to API when needed

**Meeting Point Detection:**
- After expanding nodes at current depth for one direction, check if any newly discovered nodes exist in the explored set of the opposite direction
- When a meeting point is found, reconstruct the full path by tracing back through parent pointers from both directions

**Path Reconstruction:**
- Maintain parent pointers for each node in both directions
- When meeting point is found, trace from meeting point back to start article, then from meeting point forward to end article
- Combine the two paths (reversing the backward path)

**Search Limits:**
- Maximum depth: 3 per direction (resulting in maximum 7-article chain)
- Maximum search time: 60 seconds
- Return failure if limits are exceeded

### Wikimedia API Integration

**Forward Search (Outgoing Links):**
- Use Wikimedia API to retrieve all outgoing links from a given article
- Filter to only include links in the main Wikipedia namespace (no Wikipedia:, Help:, Special:, Talk:, File:, etc.)
- Accept article titles exactly as provided by user; let Wikipedia API handle normalization
- Only called when page is not in cache

**Backward Search (Incoming Links/Backlinks):**
- Use Wikimedia API backlinks feature to retrieve pages that link to a given article
- Apply same namespace filtering as forward search
- Only called when page backlinks are not in cache

**Link Filtering:**
- Only include links to articles in the main namespace
- Exclude links with namespace prefixes (Wikipedia:, Help:, Special:, Talk:, File:, Category:, Template:, etc.)
- Exclude section anchors (treat "Article#Section" as just "Article")

### Error Handling

**Article Not Found:**
- If start or end article doesn't exist, return error with reason "Article not found"

**Wikipedia API Errors:**
- If API request fails or times out, return error with reason "API error"
- Handle rate limiting gracefully with appropriate error message

**Database Errors:**
- Handle SQLite connection errors gracefully
- Log database errors but continue with API-only mode if database fails

**No Path Found:**
- If search reaches depth limit without finding path, return error with reason "No path found within depth limit"
- Include explored_nodes count

**Search Timeout:**
- If search exceeds 60 seconds, return error with reason "Search timeout"
- Include explored_nodes count

## Implementation Notes

**State Management:**
- Single-threaded search is acceptable
- Track explored nodes count throughout search
- Maintain database connection pool or reuse connection appropriately

**Data Structures:**
- Maintain separate explored sets for forward and backward searches
- Maintain parent pointers for path reconstruction
- Track which nodes are in current frontier vs already explored

**Code Organization:**
- Separate concerns: API route handlers, search algorithm logic, Wikipedia API interaction, database operations
- Create database module for all SQLite operations
- Keep code readable and well-structured

**Performance Optimization:**
- Database caching reduces API calls significantly
- Indexes ensure fast lookups
- No expiration/invalidation needed for v2 (cache persists indefinitely)

## Deliverables
1. Frontend: Single HTML file with embedded CSS and JavaScript (with rotating circle loading indicator)
2. Backend: Flask application with API endpoint and database caching layer
3. Database: SQLite database file (created automatically on first run)
4. All components should work together to provide the complete Wikipedia chain finding functionality with improved performance through caching
