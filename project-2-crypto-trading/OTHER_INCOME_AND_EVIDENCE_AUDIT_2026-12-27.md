# Project 2 — evidence audit and alternative income research
Date: 2026-12-27
Branch: research/project2-evidence-and-other-income-2026-12-27

## Scope and guardrails
- Crypto research remains strictly historical/PAPER-only. No funded accounts, live orders, or trading-permission API keys.
- Do not claim strategy profitability without checksum-verified market data, complete coverage, reproducible out-of-sample results, and realistic costs.
- The alternative-income track is exploratory: legal, low-upfront-cost options only; do not assume guaranteed earnings or pay for subscriptions, ads, courses, inventory, or platform boosts before validating demand.
- This note records research and code inspection only. It does not assert local execution or a live deployment.

## A. Crypto research — latest repository evidence

### Latest dated research record
The latest Project 2 research log currently present on main is `EVA_RESEARCH_LOG_2026-12-25.md`. It records:
- No BTCUSDT/SOLUSDT historical archive was downloaded in that run.
- No SHA-256 checksum, timestamp/ID coverage, market backtest, markout, or PnL result was produced.
- Binance USD-M daily raw-trade archive availability must be probed per exact object; a prior public-data issue reported delays, and a known 2026-10-28 derived-archive gap must not be silently filled.
- Trade-only aggTrades can estimate signed aggressive flow, but cannot establish L2 OFI, microprice, queue position, or maker fill probability.
- Maker fill probability and post-fill markout must be measured jointly; price touching a limit is not proof of a fill.

### Source inspection performed for this checkpoint
Inspected the current main-branch source and test files:
- `eva_funding_fill_replay_v2.py` and `test_eva_funding_fill_replay_v2.py`
- `eva_settled_funding_ledger_v2.py` and `test_eva_settled_funding_ledger_v2.py`
- `eva_tick_causal_flow_v4.py` and `test_eva_tick_causal_flow_v4.py`

The funding position replay v2 uses Decimal arithmetic, explicit instrument quantity steps, rejects floats/bools, rejects duplicate fill sequences and ambiguous fills exactly at settlement, and rejects reduce-only over-close/reversal. Its visible test file contains 13 focused tests. The settled funding ledger v2 separates per-settlement cashflows and execution costs; its visible test file contains 9 tests. TICK causal-flow v4 uses explicit timestamp units, strict boolean parsing, chronological aggregate IDs, and excludes events at or after the latency-adjusted decision cutoff; its visible test file contains 10 tests.

**Evidence boundary:** these files and test definitions were inspected on GitHub, but this checkpoint did not execute them. Their presence is not a fresh test pass, exchange-data validation, or profitability evidence.

### Most useful next crypto step
Do not add another indicator or strategy variant yet. First make the market-data intake reproducible:
1. Probe exact completed UTC-day Binance USD-M BTCUSDT and SOLUSDT raw-trade archive and checksum URLs separately; record HTTP status and retrieval timestamp.
2. Download only when both archive and checksum are available; verify SHA-256 before parsing.
3. Produce a machine-readable manifest with venue, market type, symbol, UTC date, archive/checksum URL, retrieval time, archive hash, row count, first/last aggregate IDs, first/last timestamps, duplicate count, monotonicity result, and missing-interval diagnostics.
4. Keep Spot and USD-M timestamp units separate; do not transfer the Spot 2025 microsecond rule to USD-M without source confirmation.
5. Reject incomplete dates and the known 2026-10-28 candidate gap rather than interpolating or fabricating rows.
6. Only after synchronized trades and L2 data exist, run the signed-flow/depth/absorption markout study with conservative execution assumptions.

No market data or PnL is claimed in this note.

## B. Other ways to earn — first evidence-based scan

The new subtrack should test service revenue before building a large digital product. Service work can validate a real customer problem with little or no inventory or advertising spend; digital products can follow only after repeated demand is observed.

### Candidate models to test
1. **Small-business workflow automation:** simple intake forms, appointment/reminder workflows, spreadsheet cleanup, recurring reports, and document organization. Sell a narrowly scoped fixed deliverable, not vague “AI consulting.”
2. **Spreadsheet/data cleanup and reporting:** convert messy CSV/Excel exports into clean tables, reconciliations, dashboards, or recurring reports. Define inputs, output, turnaround, and acceptance criteria.
3. **Croatian/English document and website localization:** proofreading, formatting, and localization where the provider has adequate language competence; do not offer certified translation unless qualified.
4. **Reusable digital templates:** Croatian-language spreadsheet templates, checklists, calculators, or small workflow packs derived from problems already validated through service customers. Avoid building a catalogue before the first sale.
5. **Micro-tools for a narrow local niche:** a small calculator, form-to-report utility, or data conversion helper. Prefer a simple offline or low-cost prototype and a paid pilot before hosting/subscription costs.

### Platform economics checked on 2026-12-27
- Upwork states a freelancer service fee of 0–15% per contract; its free Basic plan is $0/month, but proposals use Connects and additional Connects cost extra. Do not treat applying as unlimited free. Sources: https://support.upwork.com/hc/en-us/articles/211062538-Learn-about-the-Freelancer-Service-Fee and https://www.upwork.com/pricing/freelancer
- Gumroad states direct sales cost 10% + $0.50 per transaction plus card processing (2.9% + $0.30); marketplace Discover sales carry a 30% fee. No monthly fee is stated. Low ticket prices can therefore be uneconomic. Sources: https://gumroad.com/help/article/66-gumroads-fees and https://gumroad.com/pricing
- Etsy states a $0.20 USD listing fee and a 6.5% transaction fee; Croatia Etsy Payments processing is listed at 4% + $0.30 EUR. This is not a zero-cost validation channel. Sources: https://help.etsy.com/hc/en-us/articles/360035902374-Etsy-Fee-Basics and https://help.etsy.com/hc/en-us/articles/115015628847-What-are-Payment-Processing-Fees-for-Selling-on-Etsy

### Croatia compliance checkpoint
- The Croatian official START FAQ describes registration and recordkeeping obligations for self-employed activities, including issuing invoices; it lists 2026 paušal income bands up to EUR 60,000. Source: https://start.gov.hr/st/cesta-pitanja.html
- The Tax Administration's 2026 guide describes obligations for paušal-taxed trades, including records, quarterly tax prepayments, annual PO-SD reporting, invoices/fiscalization where applicable, and contributions. Source: https://porezna-uprava.gov.hr/UserDocsImages/Arhiva/Vodici_za_porezne_obveznike/Vodi%C4%8D_pau%C5%A1alisti_a%C5%BEurirano_29_5_26.pdf
- The official Crafts Portal describes the option of domestic handicraft/secondary occupation and notes specific conditions for pensioners or persons insured on another basis. This is not a blanket exemption; the exact personal and activity conditions need official confirmation before accepting payment. Source: https://portor.gov.hr/index.php/pitanja-i-odgovori/
- EURES' Croatia page states the 2026 EUR 60,000 VAT threshold for self-employed activities. Verify current law and the activity-specific treatment with the Tax Administration before starting. Source: https://eures.europa.eu/living-and-working/living-and-working-conditions-europe/living-and-working-conditions-croatia_hr

This is a research note, not personal tax or legal advice. Platform tax handling does not remove Croatian obligations for the seller's own business registration, income reporting, contributions, or invoicing.

### Low-cost validation protocol
1. Pick one narrowly defined service and create one realistic sample deliverable using synthetic/public data only.
2. Write a one-page offer: target customer, painful task, exact deliverable, turnaround, revisions, exclusions, and pilot price.
3. Validate demand through direct, permission-based conversations with a small number of plausible businesses; do not buy ads or platform boosts.
4. Track contacts, replies, qualified problems, proposals, paid pilots, hours spent, fees, and net hourly revenue. Count only money actually received as revenue.
5. Stop or revise the offer if there is no qualified interest after a predefined small outreach batch; do not interpret likes or compliments as demand.
6. Check the correct Croatian legal/tax route before accepting payment. Avoid subscriptions and fixed costs until there is repeatable demand.

## Decision for the next cycle
- Crypto: data provenance and archive integrity gate first; no new strategy variant and no profitability claim.
- Other income: test one service-led offer before building digital products; compare net hourly revenue after platform fees and actual operating costs.
- Project 4: this branch contains no Project 4 code or activation changes. Preserve the verified 10-minute ChatGPT activation and existing stable Windows tasks; local machine state cannot be verified from GitHub.


## C. Live archive availability probe — 2026-12-27

Attempted to open the exact Binance USD-M daily checksum objects for the completed UTC date 2026-12-26:
- BTCUSDT: `https://data.binance.vision/data/futures/um/daily/aggTrades/BTCUSDT/BTCUSDT-aggTrades-2026-12-26.zip.CHECKSUM`
- SOLUSDT: `https://data.binance.vision/data/futures/um/daily/aggTrades/SOLUSDT/SOLUSDT-aggTrades-2026-12-26.zip.CHECKSUM`

The available retrieval interface returned an access/internal error for both URLs before exposing any checksum text or HTTP status. This does **not** prove that Binance's server is down or that the objects are missing; it only means this runtime could not verify them through the current retrieval path.

Result: no checksum text, archive bytes, SHA-256 verification, row count, continuity result, or market-data backtest was obtained. Keep the data gate closed. Do not treat the tool access error as a missing-archive finding or as a market signal.
