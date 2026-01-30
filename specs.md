# Wikipedia Chain Finder - Project Specification

## Overview
Build a web application that finds the shortest chain of Wikipedia articles connecting two given articles using bidirectional iterative deepening search.

## Technology Stack
- **Frontend**: HTML, CSS, Vanilla JavaScript
- **Backend**: Python Flask
- **API**: Wikimedia API for retrieving article links

## Frontend Requirements

### User Interface
- Two input boxes for start and end article titles
- Submit button to initiate search
- Simple loading indicator while search is running
- Results display area showing:
  - The path as a list of clickable Wikipedia article links
  - "Explored X nodes" statistic
  - Clear error messages when search fails

### Frontend Behavior
- Send POST request to backend API with start and end article titles
- Display loading state during search
- Render results or error messages based on API response
- Make article titles in results clickable links to Wikipedia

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

### Search Algorithm: Bidirectional Iterative Deepening

**Core Approach:**
- Run two iterative deepening searches simultaneously: one forward from start, one backward from end
- Both directions increment depth synchronously (both complete depth 1, then both complete depth 2, etc.)
- At each depth level, complete forward search first, then backward search
- Check for meeting point after expanding each frontier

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

**Backward Search (Incoming Links/Backlinks):**
- Use Wikimedia API backlinks feature to retrieve pages that link to a given article
- Apply same namespace filtering as forward search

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

**No Path Found:**
- If search reaches depth limit without finding path, return error with reason "No path found within depth limit"
- Include explored_nodes count

**Search Timeout:**
- If search exceeds 60 seconds, return error with reason "Search timeout"
- Include explored_nodes count

## Implementation Notes

**State Management:**
- Single-threaded search is acceptable
- No caching required for version 1
- Track explored nodes count throughout search

**Data Structures:**
- Maintain separate explored sets for forward and backward searches
- Maintain parent pointers for path reconstruction
- Track which nodes are in current frontier vs already explored

**Code Organization:**
- Separate concerns: API route handlers, search algorithm logic, Wikipedia API interaction
- Keep code readable and well-structured for a coding agent to implement

## Deliverables
1. Frontend: Single HTML file with embedded CSS and JavaScript
2. Backend: Flask application with API endpoint
3. Both components should work together to provide the complete Wikipedia chain finding functionality