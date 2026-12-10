Token estimate — contentbu at `a1ed652`, 2026-12-01

Per file: what an agent reads today to know what applies to it (the instruction files plus every doc that mentions the file) against BitaBu's `context_for` answer. Tokens estimated as characters / 4. Real Claude Code chats, measured the same day, gave −6% and −35% of context: see
[`2026-12-01-contentbu-empirical.md`](2026-12-01-contentbu-empirical.md).

Instruction files (9, ~9,981 tokens): `.kiro/steering/contentbu.md`, `.kiro/steering/new-app.md`, `.kiro/steering/new-industry.md`, `.kiro/steering/privacy.md`, `.kiro/steering/product.md`, `.kiro/steering/structure.md` …

| File | Docs that mention it | Today (tokens) | BitaBu (tokens) | Ratio |
|---|---:|---:|---:|---:|
| `apps/contentbu/private-capture/page/strings.tx.en.ts` | 2 | 86,552 | 2,117 | 41× |
| `apps/contentbu/private-capture/page/transactions.ts` | 3 | 107,022 | 2,302 | 46× |
| `apps/contentbu/private-capture/page/strings.tx.es.ts` | 2 | 86,552 | 2,117 | 41× |
| `apps/contentbu/private-capture/tests/tx-screen.test.ts` | 1 | 67,463 | 1,734 | 39× |
| `apps/contentbu/private-capture/tests/tx-router.test.ts` | 1 | 67,463 | 1,639 | 41× |
| **average** | | **83,010** | **1,981** | **42×** |
