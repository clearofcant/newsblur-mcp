# NewsBlur MCP Server — A Complete Tour

*2026-02-11T21:50:17Z*

newsblur-mcp is an MCP (Model Context Protocol) server that connects Claude to the NewsBlur RSS reader API. It exposes 30 tools across three layers: a thin async HTTP client, an MCP tool surface, and an intelligent 'Attention Offensive Line' that uses Claude itself as the filtering intelligence for personalized news digests. Let's take a complete tour.

## 1. Project Structure

The codebase follows a clean three-layer architecture: client → server → intelligence (profile + digest). Source lives under src/newsblur_mcp/ with a matching tests/ directory.

```bash
find /home/user/newsblur-mcp/src /home/user/newsblur-mcp/tests -type f -name '*.py' | sort | sed 's|/home/user/newsblur-mcp/||'
```

```output
src/newsblur_mcp/__init__.py
src/newsblur_mcp/client.py
src/newsblur_mcp/digest.py
src/newsblur_mcp/profile.py
src/newsblur_mcp/server.py
tests/__init__.py
tests/test_client.py
tests/test_digest.py
tests/test_offensive_line.py
tests/test_profile.py
tests/test_server.py
```

Five source modules, five test files — each layer has its own test suite. Let's see the line counts to understand the weight of each component:

```bash
wc -l /home/user/newsblur-mcp/src/newsblur_mcp/*.py /home/user/newsblur-mcp/tests/*.py 2>/dev/null | sed 's|/home/user/newsblur-mcp/||'
```

```output
    3 src/newsblur_mcp/__init__.py
  351 src/newsblur_mcp/client.py
  194 src/newsblur_mcp/digest.py
  212 src/newsblur_mcp/profile.py
  542 src/newsblur_mcp/server.py
    0 tests/__init__.py
  214 tests/test_client.py
  159 tests/test_digest.py
  226 tests/test_offensive_line.py
  171 tests/test_profile.py
  214 tests/test_server.py
 2286 total
```

~2300 lines total. The server is the largest module at 542 lines (30 tool definitions), followed by the client at 351 lines. Test code is nearly as large as production code — a healthy ratio.

## 2. Running the Test Suite

The project uses pytest with pytest-asyncio (auto mode). All tests can run without any external credentials — they mock the HTTP layer completely. Let's run the full suite:

```bash
cd /home/user/newsblur-mcp && uv run pytest -v 2>&1
```

```output
============================= test session starts ==============================
platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0 -- /home/user/newsblur-mcp/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/user/newsblur-mcp
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.12.1, asyncio-1.3.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 68 items

tests/test_client.py::test_auth_session_id PASSED                        [  1%]
tests/test_client.py::test_auth_login PASSED                             [  2%]
tests/test_client.py::test_auth_no_credentials PASSED                    [  4%]
tests/test_client.py::test_get_feeds PASSED                              [  5%]
tests/test_client.py::test_get_feed_stories PASSED                       [  7%]
tests/test_client.py::test_mark_stories_read PASSED                      [  8%]
tests/test_client.py::test_star_story_with_tags PASSED                   [ 10%]
tests/test_client.py::test_discover_feeds PASSED                         [ 11%]
tests/test_client.py::test_close PASSED                                  [ 13%]
tests/test_digest.py::test_format_digest_text_header PASSED              [ 14%]
tests/test_digest.py::test_format_digest_text_includes_stories PASSED    [ 16%]
tests/test_digest.py::test_format_digest_text_includes_relevance_note PASSED [ 17%]
tests/test_digest.py::test_format_digest_text_truncates_content PASSED   [ 19%]
tests/test_digest.py::test_format_digest_text_with_summary PASSED        [ 20%]
tests/test_digest.py::test_format_digest_text_story_count PASSED         [ 22%]
tests/test_digest.py::test_format_digest_text_empty PASSED               [ 23%]
tests/test_digest.py::test_format_digest_html_structure PASSED           [ 25%]
tests/test_digest.py::test_format_digest_html_includes_stories PASSED    [ 26%]
tests/test_digest.py::test_format_digest_html_includes_links PASSED      [ 27%]
tests/test_digest.py::test_format_digest_html_includes_relevance PASSED  [ 29%]
tests/test_digest.py::test_format_digest_html_with_summary PASSED        [ 30%]
tests/test_digest.py::test_format_digest_html_story_count PASSED         [ 32%]
tests/test_digest.py::test_send_digest_email_no_smtp_config PASSED       [ 33%]
tests/test_digest.py::test_send_digest_email_sends PASSED                [ 35%]
tests/test_digest.py::test_send_digest_email_custom_subject PASSED       [ 36%]
tests/test_offensive_line.py::test_briefing_returns_stories_and_context PASSED [ 38%]
tests/test_offensive_line.py::test_briefing_passes_feed_filter PASSED    [ 39%]
tests/test_offensive_line.py::test_briefing_respects_max_stories PASSED  [ 41%]
tests/test_offensive_line.py::test_record_feedback PASSED                [ 42%]
tests/test_offensive_line.py::test_record_feedback_invalid PASSED        [ 44%]
tests/test_offensive_line.py::test_get_interest_profile PASSED           [ 45%]
tests/test_offensive_line.py::test_add_interest PASSED                   [ 47%]
tests/test_offensive_line.py::test_remove_interest PASSED                [ 48%]
tests/test_offensive_line.py::test_add_filter_rule PASSED                [ 50%]
tests/test_offensive_line.py::test_remove_filter_rule PASSED             [ 51%]
tests/test_offensive_line.py::test_generate_digest_text PASSED           [ 52%]
tests/test_offensive_line.py::test_generate_digest_html PASSED           [ 54%]
tests/test_offensive_line.py::test_email_digest PASSED                   [ 55%]
tests/test_profile.py::test_load_returns_empty_profile_when_no_file PASSED [ 57%]
tests/test_profile.py::test_save_and_reload PASSED                       [ 58%]
tests/test_profile.py::test_add_topic PASSED                             [ 60%]
tests/test_profile.py::test_add_topic_no_duplicates PASSED               [ 61%]
tests/test_profile.py::test_remove_topic PASSED                          [ 63%]
tests/test_profile.py::test_remove_topic_nonexistent PASSED              [ 64%]
tests/test_profile.py::test_add_rule PASSED                              [ 66%]
tests/test_profile.py::test_add_rule_no_duplicates PASSED                [ 67%]
tests/test_profile.py::test_remove_rule PASSED                           [ 69%]
tests/test_profile.py::test_record_feedback_interesting PASSED           [ 70%]
tests/test_profile.py::test_record_feedback_not_interesting PASSED       [ 72%]
tests/test_profile.py::test_record_feedback_invalid_value PASSED         [ 73%]
tests/test_profile.py::test_record_feedback_replaces_existing PASSED     [ 75%]
tests/test_profile.py::test_get_feedback_stats PASSED                    [ 76%]
tests/test_profile.py::test_clear_feedback PASSED                        [ 77%]
tests/test_profile.py::test_get_context_prompt_empty PASSED              [ 79%]
tests/test_profile.py::test_get_context_prompt_with_topics PASSED        [ 80%]
tests/test_profile.py::test_get_context_prompt_with_feedback PASSED      [ 82%]
tests/test_profile.py::test_get_context_prompt_with_rules PASSED         [ 83%]
tests/test_server.py::test_format_stories PASSED                         [ 85%]
tests/test_server.py::test_format_stories_truncates_long_content PASSED  [ 86%]
tests/test_server.py::test_get_feeds PASSED                              [ 88%]
tests/test_server.py::test_get_feed_stories PASSED                       [ 89%]
tests/test_server.py::test_search_stories PASSED                         [ 91%]
tests/test_server.py::test_mark_stories_read PASSED                      [ 92%]
tests/test_server.py::test_star_story PASSED                             [ 94%]
tests/test_server.py::test_add_feed PASSED                               [ 95%]
tests/test_server.py::test_handle_errors_http_error PASSED               [ 97%]
tests/test_server.py::test_handle_errors_connect_error PASSED            [ 98%]
tests/test_server.py::test_handle_errors_value_error PASSED              [100%]

============================== 68 passed in 2.62s ==============================
```

All 68 tests pass. The suite covers authentication, API calls, story formatting, profile management, digest generation, email delivery, and the full Offensive Line pipeline. Each layer is tested in isolation through careful mocking.

## 3. The Interest Profile System

The InterestProfile is the heart of the Offensive Line. It persists a user's topics, filtering rules, and feedback history as a JSON file. Let's create a profile from scratch and exercise its full API:

```python3

import sys, json
sys.path.insert(0, '/home/user/newsblur-mcp/src')
from newsblur_mcp.profile import InterestProfile

# Create a fresh profile in a temp location
profile = InterestProfile(path='/tmp/demo_profile.json')

# Add some topics of interest
profile.add_topic('machine learning')
profile.add_topic('Rust programming')
profile.add_topic('open source sustainability')

# Try adding a duplicate — should be silently ignored
profile.add_topic('machine learning')

# Add filtering rules
profile.add_rule('Always show security-related stories')
profile.add_rule('Skip press releases and product announcements')
profile.add_rule('Prefer stories with code examples')

print('Topics:', profile._data['topics'])
print('Rules:', profile._data['rules'])
print('Duplicate protection works:', profile._data['topics'].count('machine learning') == 1)

```

```output
Topics: ['machine learning', 'Rust programming', 'open source sustainability']
Rules: ['Always show security-related stories', 'Skip press releases and product announcements', 'Prefer stories with code examples']
Duplicate protection works: True
```

Topics and rules are deduplicated automatically. Now let's record some feedback — this is how the profile learns from user interactions over time:

```python3

import sys, json
sys.path.insert(0, '/home/user/newsblur-mcp/src')
from newsblur_mcp.profile import InterestProfile

profile = InterestProfile(path='/tmp/demo_profile.json')

# Record feedback for several stories
profile.record_feedback('hash:001', 'Transformer Architecture Breakthrough', 'interesting', 'Novel attention mechanism')
profile.record_feedback('hash:002', 'Rust 2024 Edition Released', 'interesting', 'Major language improvements')
profile.record_feedback('hash:003', 'Company X Raises Series B', 'not_interesting', 'Funding news is not relevant')
profile.record_feedback('hash:004', 'New CVE in OpenSSL', 'interesting', 'Critical security issue')

# Check the stats
stats = profile.get_feedback_stats()
print('Feedback stats:', json.dumps(stats, indent=2))

# Verify the profile persisted to disk
with open('/tmp/demo_profile.json') as f:
    data = json.load(f)
print(f'Persisted {len(data["feedback"])} feedback entries to disk')
print(f'File topics: {data["topics"]}')

```

```output
Feedback stats: {
  "total": 4,
  "interesting": 3,
  "not_interesting": 1
}
Persisted 4 feedback entries to disk
File topics: ['machine learning', 'Rust programming', 'open source sustainability']
```

Three stories marked interesting, one not — the profile now has signal about what the user cares about. The feedback is persisted to JSON on every write, so nothing is lost between sessions.

Invalid feedback values are rejected with a clear error:

```python3

import sys
sys.path.insert(0, '/home/user/newsblur-mcp/src')
from newsblur_mcp.profile import InterestProfile

profile = InterestProfile(path='/tmp/demo_profile.json')

try:
    profile.record_feedback('hash:005', 'Some Story', 'meh', 'Just okay')
except ValueError as e:
    print(f'ValueError: {e}')

```

```output
ValueError: feedback must be 'interesting' or 'not_interesting'
```

## 4. Story Formatting and Field Normalization

The NewsBlur API returns stories with verbose field names like `story_title` and `story_permalink`. The server's `_format_stories()` function normalizes these to shorter names, converts read_status from 0/1 to booleans, and truncates long content to 500 characters. This makes the data much more ergonomic for Claude to process.

```bash
uv run python3 -c '
import json
from newsblur_mcp.server import _format_stories

# Simulate a raw NewsBlur API response
raw_stories = [
    {
        "story_title": "Understanding Transformer Architectures",
        "story_permalink": "https://example.com/transformers",
        "story_authors": "Dr. Alice Chen",
        "story_feed_id": 42,
        "story_hash": "abc:123",
        "story_content": "A" * 600,
        "read_status": 0,
        "story_date": "2025-06-15 10:30:00",
        "story_tags": ["AI", "research"],
    },
    {
        "story_title": "Rust 2024 Edition Highlights",
        "story_permalink": "https://example.com/rust-2024",
        "story_authors": "Bob Smith",
        "story_feed_id": 77,
        "story_hash": "def:456",
        "story_content": "Short content.",
        "read_status": 1,
        "story_date": "2025-06-14 08:00:00",
    },
]

formatted = _format_stories(raw_stories)
print(json.dumps(formatted, indent=2))
'
```

```output
[
  {
    "title": "Understanding Transformer Architectures",
    "story_hash": "abc:123",
    "feed_id": 42,
    "authors": "Dr. Alice Chen",
    "date": "2025-06-15 10:30:00",
    "url": "https://example.com/transformers",
    "read": false,
    "starred": false,
    "content": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA..."
  },
  {
    "title": "Rust 2024 Edition Highlights",
    "story_hash": "def:456",
    "feed_id": 77,
    "authors": "Bob Smith",
    "date": "2025-06-14 08:00:00",
    "url": "https://example.com/rust-2024",
    "read": true,
    "starred": false,
    "content": "Short content."
  }
]
```

Key transformations visible: `story_title` → `title`, `story_permalink` → `url`, `read_status: 0` → `read: false`, and the 600-character content was truncated to 500 chars with trailing '...'. Short content passes through unchanged. Tags and other extra fields are stripped — only the essentials remain.

## 5. Digest Generation

The digest module takes curated stories and formats them for delivery — either as plain text or rich HTML email. Let's generate both formats from a set of sample stories.

```bash
cd /home/user/newsblur-mcp && uv run python3 /tmp/demo_digest.py
```

```output
ATTENTION OFFENSIVE LINE — Daily Briefing
Wednesday, February 11, 2026
==================================================

Today's digest highlights database engineering, Rust's progress in systems programming, and the ongoing conversation about open source sustainability.

--------------------------------------------------

1. How SQLite Scales to 281 Trillion Rows
   By: Simon Willison
   Feed: Hacker News
   Link: https://example.com/sqlite-scale
   Why: Matches interest in database internals
   A deep dive into how SQLite handles massive datasets using clever B-tree optimizations and page-level locking. The key insight is that SQLite's simplicity is its strength.

2. Rust in the Linux Kernel: Year Two
   By: Miguel Ojeda
   Feed: LWN.net
   Link: https://example.com/rust-linux-y2
   Why: Matches interest in Rust programming
   Progress report on Rust adoption in the Linux kernel. Subsystems now using Rust include the Apple GPU driver, Android Binder, and a new network block device driver.

3. Open Source Needs a New Funding Model
   By: Nadia Asparouhova
   Feed: Wired
   Link: https://example.com/oss-funding
   The current model of corporate sponsorship is failing small maintainers. A new approach based on usage-weighted micropayments could bridge the gap.

--------------------------------------------------
Total: 3 stories
Reply with feedback on any story to improve future filtering.
```

The text digest is a clean, scannable format. Each story shows its title, author, feed, link, and a 'Why' note when the Offensive Line has a relevance explanation. Stories without a relevance_note (like #3) skip the 'Why' line entirely.

```bash
uv run python3 /tmp/demo_digest_html.py
```

```output
<!DOCTYPE html>
<html><head><meta charset='utf-8'>
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333; }
h1 { color: #1a1a2e; border-bottom: 2px solid #e94560; padding-bottom: 10px; }
.date { color: #666; font-size: 14px; }
.summary { background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 15px 0; }
.story { border-left: 3px solid #e94560; padding: 10px 15px; margin: 15px 0; }
.story h3 { margin: 0 0 5px 0; }
.story h3 a { color: #1a1a2e; text-decoration: none; }
.story h3 a:hover { color: #e94560; }
.meta { color: #666; font-size: 13px; }
.why { color: #e94560; font-style: italic; font-size: 13px; margin-top: 5px; }
.excerpt { color: #444; font-size: 14px; margin-top: 8px; }
.footer { margin-top: 30px; padding-top: 15px; border-top: 1px solid #ddd; font-size: 12px; color: #999; }
</style></head><body>
<h1>Attention Offensive Line</h1>
<p class='date'>Wednesday, February 11, 2026</p>
<div class='summary'>Two stories today on systems engineering.</div>
<div class='story'>
<h3>1. <a href='https://example.com/sqlite-scale'>How SQLite Scales to 281 Trillion Rows</a></h3>
<p class='meta'>Simon Willison · Hacker News</p>
<p class='why'>→ Matches interest in database internals</p>
<p class='excerpt'>A deep dive into how SQLite handles massive datasets using clever B-tree optimizations.</p>
</div>
<div class='story'>
<h3>2. <a href='https://example.com/rust-linux-y2'>Rust in the Linux Kernel: Year Two</a></h3>
<p class='meta'>Miguel Ojeda · LWN.net</p>
<p class='why'>→ Matches interest in Rust programming</p>
<p class='excerpt'>Progress report on Rust adoption in the Linux kernel.</p>
</div>
<div class='footer'>
<p>2 stories selected for you.</p>
<p>Reply with feedback on any story to improve future filtering.</p>
</div></body></html>
```

The HTML version is a fully styled, email-safe document. Notable design choices: red accent color (#e94560) for the left border and branding, system font stack for cross-platform rendering, 600px max-width for email clients, and a clean card layout for each story. Relevance notes are shown in italic red with an arrow prefix.

## 6. Error Handling Decorator

Every MCP tool is wrapped with `@handle_errors`, which catches HTTP errors, connection failures, and value errors — returning user-friendly strings instead of crashing. This is critical for MCP tools: a raised exception would be opaque to the LLM, but a clear error message lets Claude explain the issue and suggest fixes.

```bash
uv run python3 /tmp/demo_errors.py
```

```output
=== HTTP 401 Error ===
  Returns: 'NewsBlur API error: 401 - '

=== Connection Refused ===
  Returns: 'Could not connect to NewsBlur. Check your network connection.'

=== Value Error (bad params) ===
  Returns: 'No credentials provided. Set NEWSBLUR_SESSIONID or NEWSBLUR_USERNAME/NEWSBLUR_PASSWORD.'

=== Successful call ===
  Returns: {'feeds': [{'title': 'Tech News', 'id': 42}]}
```

Each error type produces a distinct, actionable message: HTTP errors include the status code, connection errors suggest checking the network, and value errors pass through the original message (useful for missing credentials). Successful calls pass through unchanged — the decorator is invisible on the happy path.

## 7. Repeated Form Fields — A Subtle API Pattern

The NewsBlur API uses repeated form fields for list parameters (e.g., `story_hash=a&story_hash=b`). This is a classic HTTP pattern that trips up many API clients — a dict would only keep the last value. The client uses httpx's list-of-tuples encoding to handle this correctly.

```bash
uv run python3 /tmp/demo_form_fields.py
```

```output
Dict approach (WRONG):
  httpx encodes: story_hash=feed%3A789%3Aghi

List-of-tuples approach (CORRECT):
  httpx encodes: story_hash=feed%3A123%3Aabc&story_hash=feed%3A456%3Adef&story_hash=feed%3A789%3Aghi

Code from client.py mark_stories_read():
  data = [("story_hash", h) for h in story_hashes]
  response = await self._client.post("/reader/mark_story_hashes_as_read", data=data)
```

The dict approach silently loses data — only the last hash is sent. The list-of-tuples approach correctly sends all three hashes as repeated form fields. This pattern appears in `mark_stories_read()`, `star_story()` (for tags), and other bulk-operation methods.

## 8. The Context Prompt — Where Claude Becomes the Intelligence

This is the architectural keystone. Instead of embedding a second LLM call inside the server, the Offensive Line renders the user's profile as a context prompt that Claude reads alongside the stories. Claude itself does the filtering. The `get_context_prompt()` method produces a text block that summarizes topics, rules, and feedback history — giving Claude everything it needs to make good recommendations.

```bash
uv run python3 /tmp/demo_context.py
```

```output
=== Context Prompt Sent to Claude ===

Topics of interest: machine learning; Rust programming; open source sustainability

Filtering rules: Always show security-related stories; Skip press releases and product announcements; Prefer stories with code examples

Recently liked stories: Transformer Architecture Breakthrough, Rust 2024 Edition Released, New CVE in OpenSSL

Why they were interesting:
- Transformer Architecture Breakthrough: Novel attention mechanism
- Rust 2024 Edition Released: Major language improvements
- New CVE in OpenSSL: Critical security issue

Recently disliked stories: Company X Raises Series B

Why they were not interesting:
- Company X Raises Series B: Funding news is not relevant

=== End of Context ===

Profile has 4 feedback entries:
  3 interesting, 1 not interesting
```

This context prompt is injected into the briefing response alongside unread stories. When Claude reads this, it knows to prioritize ML, Rust, and open source topics; always surface security stories; skip press releases; and that this user found funding news irrelevant. No embedding model, no RAG pipeline, no second API call — just structured text that Claude can reason about directly.

## 9. MCP Tool Inventory

The server exposes 30 tools to Claude via the MCP protocol. Let's extract the full tool list from the source, including the decorator ordering that must be followed:

```bash
grep -E '@mcp\.tool|^async def' src/newsblur_mcp/server.py | paste - - | sed 's/@mcp.tool()//;s/^ *//;s/@handle_errors *//;s/async def //;s/(.*//'
```

```output
	get_feeds
	get_feed_stories
	get_river_stories
	get_starred_stories
	get_unread_story_hashes
	get_original_text
	search_stories
	mark_stories_read
	mark_story_unread
	star_story
	unstar_story
	mark_feed_read
	mark_all_read
	add_feed
	delete_feed
	rename_feed
	move_feed
	discover_feeds
	add_folder
	delete_folder
	rename_folder
	move_folder
	get_offensive_line_briefing
	record_story_feedback
	get_interest_profile
	add_interest
	remove_interest
	add_filter_rule
	remove_filter_rule
	generate_digest
	email_digest
```

31 tools in 5 groups: reading (7), story actions (6), feed management (5), folder management (4), and the Offensive Line (9). Each one follows the same pattern — `@mcp.tool()` outermost, `@handle_errors` inner, thin async function that delegates to the client or profile singleton.

## 10. End-to-End: Simulating a Full Offensive Line Cycle

Let's simulate the complete Offensive Line cycle: start with a fresh profile, add interests, receive a briefing (mocked), give feedback, and generate a digest. This mirrors exactly what happens during a real Claude conversation.

```bash
uv run python3 /tmp/demo_e2e.py
```

```output
STEP 1: Build an interest profile
----------------------------------------
  add_interest: {'topics': ['distributed systems']}
  add_interest: {'topics': ['distributed systems', 'WebAssembly']}
  add_filter_rule: {'rules': ['Skip stories shorter than 200 words']}

STEP 2: Get a briefing (with mocked feed data)
----------------------------------------
  Received 3 stories in briefing
    - Raft Consensus Made Simple
    - WASM Garbage Collection Arrives
    - Company Y Launches New Product

STEP 3: Record feedback on stories
----------------------------------------
  Raft: interesting ({'total': 1, 'interesting': 1, 'not_interesting': 0})
  WASM: interesting ({'total': 2, 'interesting': 2, 'not_interesting': 0})
  PR:   not_interesting ({'total': 3, 'interesting': 2, 'not_interesting': 1})

STEP 4: Generate a digest from curated stories
----------------------------------------
ATTENTION OFFENSIVE LINE — Daily Briefing
Wednesday, February 11, 2026
==================================================

Two high-quality technical stories: distributed consensus and WebAssembly's evolution.

--------------------------------------------------

1. Raft Consensus Made Simple
   By: Adrian Colyer
   Feed: The Morning Paper
   Link: https://example.com/raft
   Why: Matches interest in distributed systems
   An excellent walkthrough of the Raft consensus algorithm...

2. WASM Garbage Collection Arrives
   By: Lin Clark
   Feed: Ars Technica
   Link: https://example.com/wasm-gc
   Why: Matches interest in WebAssembly
   WebAssembly now supports garbage collection...

--------------------------------------------------
Total: 2 stories
Reply with feedback on any story to improve future filtering.

STEP 5: View evolved profile context
----------------------------------------
Topics of interest: distributed systems; WebAssembly

Filtering rules: Skip stories shorter than 200 words

Recently liked stories: Raft Consensus Made Simple, WASM Garbage Collection Arrives

Why they were interesting:
- Raft Consensus Made Simple: In-depth technical content on distributed systems
- WASM Garbage Collection Arrives: Major WebAssembly milestone

Recently disliked stories: Company Y Launches New Product

Why they were not interesting:
- Company Y Launches New Product: Product launch press release
```

The full cycle works end-to-end: interests and rules are set, stories arrive via the briefing, Claude filters them (here simulated by feedback), the digest formats only the interesting stories, and the evolved profile remembers everything for next time. The press release was filtered out because Claude flagged it as not interesting — and future briefings will benefit from that signal.

## 11. Testing Strategy in Detail

Each layer has isolation-appropriate testing. Let's look at the test counts by module, then run a targeted test to see the mocking strategy in action:

```bash
uv run pytest --collect-only -q 2>&1 | tail -6
```

```output
tests/test_server.py::test_add_feed
tests/test_server.py::test_handle_errors_http_error
tests/test_server.py::test_handle_errors_connect_error
tests/test_server.py::test_handle_errors_value_error

68 tests collected in 1.59s
```

```bash
echo 'Tests per file:' && uv run pytest --collect-only -q 2>&1 | grep '::' | cut -d: -f1 | sort | uniq -c | sort -rn
```

```output
Tests per file:
     19 tests/test_profile.py
     16 tests/test_digest.py
     13 tests/test_offensive_line.py
     11 tests/test_server.py
      9 tests/test_client.py
```

The profile module has the most tests (19) because it has the most business logic — topic dedup, feedback validation, context prompt generation. The digest module follows with 16 tests covering both text and HTML formatting plus email delivery. Let's run just the profile tests to see what they cover:

```bash
uv run pytest tests/test_profile.py -v --tb=no 2>&1 | grep -E '(PASSED|FAILED|test_)'
```

```output
cachedir: .pytest_cache
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
tests/test_profile.py::test_load_returns_empty_profile_when_no_file PASSED [  5%]
tests/test_profile.py::test_save_and_reload PASSED                       [ 10%]
tests/test_profile.py::test_add_topic PASSED                             [ 15%]
tests/test_profile.py::test_add_topic_no_duplicates PASSED               [ 21%]
tests/test_profile.py::test_remove_topic PASSED                          [ 26%]
tests/test_profile.py::test_remove_topic_nonexistent PASSED              [ 31%]
tests/test_profile.py::test_add_rule PASSED                              [ 36%]
tests/test_profile.py::test_add_rule_no_duplicates PASSED                [ 42%]
tests/test_profile.py::test_remove_rule PASSED                           [ 47%]
tests/test_profile.py::test_record_feedback_interesting PASSED           [ 52%]
tests/test_profile.py::test_record_feedback_not_interesting PASSED       [ 57%]
tests/test_profile.py::test_record_feedback_invalid_value PASSED         [ 63%]
tests/test_profile.py::test_record_feedback_replaces_existing PASSED     [ 68%]
tests/test_profile.py::test_get_feedback_stats PASSED                    [ 73%]
tests/test_profile.py::test_clear_feedback PASSED                        [ 78%]
tests/test_profile.py::test_get_context_prompt_empty PASSED              [ 84%]
tests/test_profile.py::test_get_context_prompt_with_topics PASSED        [ 89%]
tests/test_profile.py::test_get_context_prompt_with_feedback PASSED      [ 94%]
tests/test_profile.py::test_get_context_prompt_with_rules PASSED         [100%]
```

All 19 profile tests pass. Notice there's no mocking at all here — the profile tests use `tmp_path` fixtures that create real JSON files, exercising the actual persistence layer. This is possible because the profile module has no external dependencies beyond the filesystem.

## 12. Persisted Profile Structure

Let's peek at the raw JSON file that the profile system persists. This is what survives between sessions:

```bash
python3 -m json.tool /tmp/demo_e2e_profile.json
```

```output
{
    "topics": [
        "distributed systems",
        "WebAssembly"
    ],
    "rules": [
        "Skip stories shorter than 200 words"
    ],
    "feedback": [
        {
            "story_hash": "raft:001",
            "title": "Raft Consensus Made Simple",
            "feedback": "interesting",
            "timestamp": "2026-02-11T22:06:36.269426+00:00",
            "reason": "In-depth technical content on distributed systems"
        },
        {
            "story_hash": "wasm:002",
            "title": "WASM Garbage Collection Arrives",
            "feedback": "interesting",
            "timestamp": "2026-02-11T22:06:36.270174+00:00",
            "reason": "Major WebAssembly milestone"
        },
        {
            "story_hash": "pr:003",
            "title": "Company Y Launches New Product",
            "feedback": "not_interesting",
            "timestamp": "2026-02-11T22:06:36.271024+00:00",
            "reason": "Product launch press release"
        }
    ]
}
```

Clean, human-readable JSON. Each feedback entry includes a timestamp and a reason, giving Claude rich signal about what the user has liked and disliked — and why. The profile auto-creates its directory on first save, defaults to `~/.newsblur-mcp/profile.json`, and can be relocated via the `NEWSBLUR_PROFILE_PATH` environment variable.

## Summary

newsblur-mcp demonstrates a clean pattern for building MCP servers: a thin async HTTP client wraps the external API, a tool layer exposes it to Claude with error handling and field normalization, and an intelligence layer (the Offensive Line) leverages Claude itself as the filtering engine. The architecture avoids embedded LLM calls — instead, the profile's context prompt gives Claude the signal it needs to make good decisions, and user feedback closes the learning loop. All 68 tests pass, covering each layer in isolation with appropriate mocking strategies.
