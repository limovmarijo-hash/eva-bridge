# Project 2 — first alternative-income service pilot
Date: 2026-12-27
Status: research proposal with a verified synthetic demo; not yet offered to customers; no revenue claimed.

## Decision
Test one narrowly scoped service before building a digital product:

**Excel/CSV cleanup and a simple recurring business report.**

This is a low-capital, manually deliverable service with a concrete before/after result. It is a demand hypothesis, not a validated business.

## Why this is the first test
- The European Commission's 2026 Croatia country report says 46% of surveyed businesses report difficulties with public-administration services; 32% report operational delays, 24% higher costs and 8% lost business opportunities. This supports a general administrative-friction problem, not specifically willingness to pay for spreadsheet cleanup.
- AmCham Croatia's 2026 business-environment survey reports administrative-process automation among the leading AI-use/planned-use categories (59%). This is a member-company survey and should not be generalized to all Croatian microbusinesses.
- Enterprise Europe Network published a Croatian IT-craft partner offer describing Excel/VBA automation, data-quality controls and automated reporting for SMEs and larger organizations. This demonstrates an existing commercial service category, not its market size.
- Upwork's official fee page currently states a variable freelancer fee of 0–15% per contract. Platform fees and any paid proposal tools must be included in unit economics; no paid subscription is required for this first validation.

Sources:
- European Commission, Country Report — Croatia: https://economy-finance.ec.europa.eu/economic-surveillance-eu-member-states/country-pages-including-country-reports/country-report-croatia_en
- AmCham Croatia, Survey of the Business Environment in Croatia 2026: https://www.amcham.hr/storage/upload/gen_ebooks/AmCham---Survey-of-the-business-environment-in-croatia-2026-164534.pdf
- Enterprise Europe Network, Croatian IT craft offer: https://een.ec.europa.eu/partnering-opportunities/croatian-it-craft-offers-database-development-excelvba-automation-data
- Upwork Freelancer Service Fee: https://support.upwork.com/hc/en-us/articles/211062538-Learn-about-the-Freelancer-Service-Fee

## Pilot offer (proposed)
**Customer problem:** recurring CSV/Excel exports are inconsistent, duplicated, difficult to combine, or require manual monthly summaries.

**Bounded input:** one or two customer-provided CSV/XLSX exports, with agreed columns and a single reporting period. Start with synthetic/demo data until a real customer and safe data-handling process exist.

**Deliverables:**
1. Cleaned copy of the input file; original remains untouched.
2. Documented transformations (date/number normalization, whitespace cleanup, duplicate detection; no silent deletion of ambiguous records).
3. One summary sheet with agreed totals/categories and a small set of charts if useful.
4. A short change log and a list of unresolved data-quality exceptions.

**Explicit exclusions:** bookkeeping, tax calculations/advice, legal compliance, payment processing, access to bank accounts, handling passwords/API keys, and guarantees that source data is correct. Never upload confidential customer data to third-party AI services without explicit permission and an appropriate data-processing basis.

## Synthetic demonstration — completed and verified
Created `EVA_P2_synthetic_excel_csv_demo.xlsx` using wholly synthetic order data.
- Workbook sheets: `Ulaz_neuredan`, `Ocisceno`, `Dnevnik_promjena`, `Iznimke`, `Sazetak`.
- 31 source rows; 29 accepted cleaned rows; 1 exact duplicate excluded; 1 malformed amount isolated for manual review (not guessed).
- The workbook was reopened independently with openpyxl and sheet names/counts were checked.
- SHA-256: `4d75c92769b50758744a0833dc84670d8a4978388468d46dbe1485373f4ca5d6`.
- This proves the demo artifact's basic structure and deterministic cleaning rules only; it is not customer validation or proof of market demand.

## First validation experiment
1. Prepare a one-page Croatian offer and a short English variant; do not claim customer results or experience that do not exist.
2. Identify 10 suitable microbusiness prospects through public business contact channels; do not scrape private data or send bulk unsolicited messages.
3. Seek permission for a short problem interview or a small paid pilot. Do not do unpaid custom work beyond the synthetic demonstration.
4. Record each response: problem frequency, current workaround, time cost, willingness to pay, objections, and whether a paid pilot is requested.
5. Continue only if there is evidence of a recurring problem and at least one credible paid-pilot lead. Otherwise revise the niche/offer or stop.

## Measurement and decision gate
- Primary: qualified replies and paid-pilot interest, not likes or impressions.
- Secondary: time to deliver, rework rate, number of unresolved exceptions, customer-reported time saved.
- Unit economics: collected price minus platform/payment fees and direct costs, divided by actual delivery + sales + support hours.
- Do not set a market price from guesswork. Establish a price hypothesis only after interviewing prospects and checking comparable offers.
- No claim of revenue until payment is actually received and recorded.

## Legal and operational gate (Croatia)
Before accepting payment or issuing an invoice, verify the appropriate registered activity, tax treatment, invoicing and any applicable fiscalization obligations for the actual arrangement. Official START guidance says a provider generally must issue an invoice for each sale/service unless a statutory exception applies. This note is not tax or legal advice.
- START FAQ: https://start.gov.hr/st/cesta-pitanja.html
- Croatian Chamber of Trades and Crafts, flat-rate taxation overview: https://www.hok.hr/gospodarstvo-i-savjetovanje/obrtnicka-pocetnica/pausalno-oporezivanje-dohotka

## Current conclusion
This is the best first experiment among the five researched income paths because it can be demonstrated with synthetic data, delivered manually, and bounded tightly without upfront paid tools. Evidence supports the existence of administrative friction and a commercial category; it does **not** yet prove demand, pricing, conversion, or profitability. No customer outreach, paid service, registration, or revenue has occurred in this research step.

## Next action
The Croatian/English offer and ten-business prospect screen are now prepared; the top three public pages were revalidated on 2026-12-28 and neutral problem-interview questions were drafted. No business has been contacted. Keep this as a no-send desk-research pack: do not call, email, submit contact forms, or automate outreach without explicit authorization. Continue only with synthetic-demo verification and evidence-based refinement of the service boundary; do not accept customer files, payment, or paid work until the legal/data-handling gates above are satisfied.
