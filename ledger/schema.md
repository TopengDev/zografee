# Decision-ledger schema

One JSON object per line in `decisions.jsonl`. Each record is a labeled training
example for the taste-judge. **North star: converge to Christopher's taste** — so
the `why` field is the highest-value signal; never skip it.

| field | type | meaning |
|---|---|---|
| `ts` | ISO8601 | timestamp (UTC) |
| `job` | string | job slug (e.g. `cozy-coffeeshop-poster`) |
| `content_type` | string | `poster_illustrated` \| `poster_textheavy` \| `social_post` \| `illustration` \| `brand_graphic` |
| `phase` | enum | `brief` \| `reference_pick` \| `final_pick` \| `edit` \| `rejection` |
| `facets` | object | `{brand, audience, platform, style_tags:[...]}` — taste is FACETED by context, not global |
| `brief` | string | the request as given |
| `candidates` | array | `[{id, descriptor, source?}]` shown at this decision point |
| `chosen` | string\|null | id of the picked candidate |
| `why` | string | the REASON for the pick/edit/rejection — **the convergence signal** |
| `rejected` | array | ids explicitly rejected (negative examples) |
| `notes` | string | freeform |
| `decided_by` | enum | `human` (now) → `judge` (shadow) → `judge_auto` (autonomous) |

## How it powers autonomy
- **reference_pick + why** → style/aesthetic preferences per facet.
- **final_pick + why** → composition/treatment/legibility preferences.
- **edit** → directional corrections ("more minimal", "legibility over drama").
- **rejection** → hard negatives (what to never produce).

The consolidation ("dream") loop reads this → maintains the faceted taste profile +
craft playbook. The judge is trained/validated by replaying these records and
checking it predicts `chosen`. Agreement % = the convergence metric that gates
autonomy (per content_type).
