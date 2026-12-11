---
type: decision
id: 2026-12-10-jose-cypher-page-loads-saved-demo
status: confirmed
stage: STAGE_35
affects:
  - .github/workflows/pages.yml
  - pages/cypher.html
supersedes: 
---
The Cypher page loads the saved demo store, exported as JSON, into relate-wasm pinned with its npm integrity; the offline view stays without network.
Why: judges can run and change the queries with nothing to install, while the views keep working offline as single files
