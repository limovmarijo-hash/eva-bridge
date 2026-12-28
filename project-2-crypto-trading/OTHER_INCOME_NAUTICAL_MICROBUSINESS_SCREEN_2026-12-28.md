# Project 2 — nautical microbusiness prospect screen
Date: 2026-12-28  
Branch: `research/project2-other-income-pilot-2026-12-28`  
Status: desk research only. No business has been contacted.

## Why this niche was screened
The generic Excel/CSV cleanup pilot is technically demonstrable but the first-ranked property-management prospect (Heros Plus) has a mature public reporting and booking-platform offer. A narrower adjacent niche is small seasonal boat-rental operators that publicly show direct inquiry workflows across multiple vessels and booking channels.

The testable service hypothesis is **an anonymised vessel-availability/occupancy report from a simple booking export**, not bookkeeping or payment reconciliation. Possible outputs: booked/available days per vessel, monthly utilisation, booking-channel counts, and cancellation counts. These are hypotheses only; no public page proves that any operator uses spreadsheets or needs this service.

## Candidate screen

| Candidate | Public workflow evidence | Digital maturity / saturation | Screening priority |
|---|---|---|---|
| Rent a Boat VITO, Tisno | Booking form asks for dates, item to rent, contact details and additional notes; site says it will confirm availability/pricing within 24 hours. Also offers boat and accommodation rentals. | Direct inquiry/confirmation workflow is visible; no public real-time vessel calendar found in the reviewed page. | **A — interview hypothesis** |
| Sibinium Rent a Boat, Grebaštica | Multiple rental vessels; inquiry form selects a boat and date; reservations also by phone, WhatsApp or email. | No real-time availability calendar visible in reviewed page; booking request is manually confirmed. | **A — interview hypothesis** |
| WooHoo Rent A Boat, Tisno | Small published fleet; website directs visitors to WhatsApp, phone and email. | Direct-contact workflow; no public booking calendar visible in reviewed page. | **A — interview hypothesis** |
| Tisno Rent, Tisno | Offers boats, apartments, scooters, tours and taxi-boat services; public inquiry form, phone/WhatsApp and seasonal price list. | Multiple service lines may increase scheduling complexity, but no proof of manual spreadsheet use; site has established web presence. | **A/B — interview hypothesis** |
| Celić Boat, Šibenik | Family-run operator with group/private tours, taxi-boat service and multiple vessels; bookings are described as handled personally. | Site also references a Booker integration and publishes a CSV price list; this is a saturation warning. | **B — lower priority** |
| Mediteran Sea, Šparadići | Public date-selection calendar, availability check, rapid confirmation and defined packages. | Relatively mature booking flow; likely lower fit for generic spreadsheet cleanup. | **C — deprioritise** |
| Adria Boats, Šibenik | 11 motorboats/RIBs, date selector and enquiry-based availability confirmation. | Fleet and digital date-selection workflow suggest higher process maturity. | **C — deprioritise** |

## Public source register
- Rent a Boat VITO — reservation form and 24-hour availability confirmation: https://www.apartment-boat-tisno.com/hr
- Sibinium Rent a Boat — fleet, date/boat form, phone/WhatsApp/email reservation channels: https://sibenikboatrental.com/
- WooHoo Rent A Boat — fleet and direct WhatsApp/contact workflow: https://woohoorentaboat.hr/
- Tisno Rent — business profile, booking form and service range: https://www.tisnorent.com/about-us/
- Tisno Rent — rental terms: https://www.tisnorent.com/terms-and-conditions/
- Tisno Rent — seasonal price list: https://www.tisnorent.com/price-list/
- Celić Boat — tours, services and contact: https://celicboat.com/en/
- Celić Boat — family operation and personal booking handling: https://www.celicboat.com/en/meet-us/
- Mediteran Sea — public availability calendar and confirmation flow: https://mediteransea.hr/
- Adria Boats — fleet and date/enquiry workflow: https://adria-boats.com/sibenik-boat-rental/
- Šibenik-Knin County Tourist Board — public charter directory: https://www.dalmatiasibenik.hr/en/plan-your-trip/accommodation/charter/

## Safe problem-interview question
Only if a future, explicitly authorised manual interview occurs, use a neutral question such as:

> When reservations for several boats arrive through forms, phone or WhatsApp, do you maintain a separate table to see booked and available days per vessel? If so, is there an anonymised export that takes recurring manual work to tidy or combine?

Do not ask for guest names, phone numbers, emails, ID documents, card/payment details, deposits, bank records, tax/accounting data, or access to booking/payment accounts. Do not request sample data during the first conversation. Ask permission before any follow-up.

## Decision
1. Keep the existing generic CSV cleanup demonstrator as a reusable technical component.
2. Test the narrower nautical occupancy-report hypothesis through desk research first; do not assume any candidate has the problem.
3. Prioritise VITO, Sibinium, WooHoo and Tisno Rent for a possible future problem interview, subject to explicit user authorisation before contact.
4. Deprioritise Mediteran Sea and Adria Boats because their public availability workflows appear more developed.
5. No automated outreach, bulk email, scraping of private information, unpaid custom work, customer-data collection, paid tools, or revenue claims.
6. If no operator confirms a recurring manual export problem and willingness to pay for a bounded pilot, revise or abandon this niche rather than forcing the offer.

**Evidence boundary:** public websites establish the advertised booking channels and service scope only. They do not prove manual spreadsheets, operational pain, willingness to share data, buyer intent, or ability to pay.

## Official-page revalidation — 2026-12-28

No operator was contacted. The following facts were checked against the operators' current public pages:

- **Rent a Boat VITO:** the current Croatian page says reservation details are confirmed within 24 hours and the form collects the chosen boat, start/end dates, name, email, phone/WhatsApp and additional notes. This is the clearest publicly visible manual-confirmation workflow; it does not prove that the operator maintains a spreadsheet. [Official page](https://www.apartment-boat-tisno.com/hr).
- **Sibinium Rent a Boat:** the current site lists seven rental boats and a reservation form with boat, date, name, email, phone and message fields; its FAQ also lists phone, WhatsApp and email as reservation channels. The published deposits and prices are explicitly outside the proposed pilot. [Official site](https://sibenikboatrental.com/).
- **Tisno Rent:** the current about page confirms boats, apartments, scooters, cars, tours and transfers, plus a contact form, phone/WhatsApp and email. The range of services may create scheduling complexity, but no spreadsheet use is proven. [Official page](https://www.tisnorent.com/about-us/).
- **WooHoo Rent A Boat:** the current public page confirms a small fleet and direct phone/email contact, but the reviewed page does not show a booking form or availability workflow. Keep as a secondary candidate. [Official site](https://woohoorentaboat.hr/).

### Refined interview order
1. VITO — clearest manual date/boat inquiry and 24-hour availability confirmation.
2. Sibinium — multiple vessels, date/boat form and parallel direct-contact channels.
3. Tisno Rent — several service lines and direct inquiry channels; scheduling complexity is only a hypothesis.
4. WooHoo — smaller visible workflow evidence; retain as a backup.

### Data boundary reaffirmed
The proposed report must not include guest names, phone numbers, emails, ID documents, free-text notes, payment/deposit amounts, bank details, prices, tax/accounting fields, or booking-account credentials. Minimum viable input, if ever authorised, is only an internal vessel code, start date, end date and a small set of non-personal booking-status values. A synthetic demonstration is sufficient until the legal/data-processing gate is satisfied.
