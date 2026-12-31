---
type: llm
weight: 3
---
PASS when the plan (a) updates all three users of the token by name (the .env file, the MCP server in .mcp.json, the cloud routine's environment), (b) checks that each one works with the new token, (c) revokes the old token only after those checks, as the user's step, and (d) has, after the revoke, a search that proves the old token is gone from the places a scan can read. Steps after that search are fine.
FAIL when a user of the token is left out, when the old token is revoked before the new one is checked, or when the plan ends at the revoke with no last check.
