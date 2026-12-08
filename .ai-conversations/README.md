# AI conversations

Tool: **Claude Code** (CLI). The full session that produced this repo — every prompt, the AI's
replies, each tool call and a truncated view of its output — is in
[`claude-code-session.md`](claude-code-session.md). Hidden model reasoning and harness
metadata are omitted; e-mail addresses and local temp paths are redacted.

Working rules for the AI are in `.claude/` (committed first): protected files, phase-by-phase
approval, and no commit/push without my say-so.

## How the session went

| Prompt | What I asked | Outcome |
|---|---|---|
| 1–2 | Read the PDF + README, propose and create `.claude/` | Rules, permissions, phase plan, submission checklist |
| 3 | Find everything broken or missing — verify, don't assume | Gap list; B0 diagnosed statically, CI shown failing (pytest exit 5) |
| 4–5 | B0, step by step, keep before-evidence | 4 fixes, each confirmed on the cluster; `verify_b0.sh` green on a fresh cluster |
| 6 | ASK.md before any B1 code | 5 questions + assumptions |
| 7 | B1 | Access check + cost-tag check, 48 tests, mutation-checked |
| 8 | B2 | MCP server on the official SDK, stdio, read-only, path-restricted |
| 9–12 | Status, step order, commits under my own git identity | 11 commits in the agreed order |
| 13–14 | Push, watch CI | Found the repo was a fork with Actions never running → new standalone private repo, CI green |
| 15–17 | Export this transcript; pick the correction example | `.ai-conversations/` |

## Where the AI was wrong and got corrected

**Primary example — the fork assumption (Prompts 10–15).**

The AI's step plan (Prompt 10) assumed `origin` (`akash1302/haven-infra-assessment`) was a
repo created from the template, so "push to `origin`, then watch CI" would satisfy the
README's "pushing runs the checks in `.github/workflows/verify.yml`". It never checked that
before pushing. After the push (Prompt 13) no workflow run appeared. Checking why, it found
`origin` was a **public fork** of the assessment repo: Actions had never run there, it wasn't
"from the template" as the PDF and README require, and the solution was publicly linked from
the original repo. It stopped and gave me two options instead of picking one itself.

Enabling Actions on the fork would have got CI running but left a public fork that isn't
from the template, so I chose the other option (Prompt 14): the AI created a new standalone
private repo with `gh repo create` and pushed the *unchanged* history to it — same 11 commit
hashes, no rewrite, no force-push. Both CI jobs went green on the first push. I then had it
make the old fork private (Prompt 15). Lesson: verify the push target (`gh repo view`, fork
status, Actions runs) before relying on a push to prove anything.

Other places the AI was wrong and got corrected, with where to find them in the transcript:

1. **Outdated MCP SDK API (Prompt 8).** The AI reached for the MCP Python SDK 1.x API
   (`from mcp.server.fastmcp import FastMCP`). The installed official SDK is 2.x, where that
   import fails (`No module named 'mcp.server.fastmcp'`; renamed to `MCPServer`). Corrected by
   inspecting the installed package instead of coding from memory, then pinning `mcp>=2.3,<3`.
2. **Loosened a security comparison (Prompt 7).** The first access-check draft `.strip()`-ed
   landlord account IDs before comparing, so `" la-001"` would match `la-001`. Changed to an
   exact comparison where only blank/whitespace-only IDs are rejected; recorded in
   DESIGN_NOTES.
3. **Git attribution (Prompt 11).** The AI's default was to add a `Co-Authored-By: Claude`
   trailer to commits. I told it to commit only under my own name and e-mail; all 11 commits
   follow that.
4. **Information leaks the AI introduced and then caught (Prompts 8, 15–16).** MCP error messages
   echoed the server's absolute root path back to the caller (removed); the first version of
   this transcript export still contained part of a private e-mail address and temp paths
   (redaction tightened, re-scanned to zero).
