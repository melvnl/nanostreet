# Project documents

| Document | Contents |
|---|---|
| [brief.md](brief.md) | What the take-home asks for, the current status, and the gaps the brief left open |
| [api-quirks.md](api-quirks.md) | How Yahoo Finance and CoinGecko behaved when called, and what the backend does about it |
| [adr/](adr/) | One architecture decision record (ADR) per decision that is costly to reverse |

`DECISIONS.md` in the repository root is the one-page summary the brief asks for. These documents hold the detail behind it.

## Why this folder exists

I normally build with AI agents through a "Software Factory" workflow: a product brief, a PRD, specs with acceptance criteria, ADRs and task files, with my approval at each gate. That setup adds 26 workflow files and about 15 project documents, which is too much for a 4 to 8 hour take-home. I kept the parts that pay off at this size: the brief, the findings, the decision records, tests written with the code, and a review pass separate from the implementation.
