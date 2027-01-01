# Projekt 4 — Spiralni sustav napretka Eve, ciklus 60

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 59 / PR #123
Radna grana: `research/project4-configured-path-link-guard-cycle60-2026-12-28`

## 1. Neovisni nalaz

Neovisni pregled ciklusa 59/58 otkrio je da Bridge pri učitavanju konfiguracije poziva `Path.resolve()` za `handoff_outbox` i `gpt_response_inbox`. Time se konfigurirani symlink/junction predak kanonizira prije ulaska u metode koje ga trebaju odbiti. Postojeće provjere leaf direktorija zato nisu dovoljne za stvarno konfiguriranu putanju. Provjere `resolve().parent == parent.resolve()` također ne dokazuju da putanja nije prolazila kroz link.

## 2. Izolirana korekcija

- Sačuvati konfigurirane inbox/outbox putanje bez prethodnog `resolve()`.
- Dodati zajedničku provjeru svih postojećih komponenti putanje, uključujući symlink/junction pretke.
- Odbiti lexical `..` komponente.
- Primijeniti provjeru na handoff outbox, pojedinačne outbox datoteke, GPT response inbox, `processed` direktorij i receipt ciljeve.
- Ponoviti provjeru nakon stvaranja inbox direktorija i prije završne objave.
- Dodati regresije za symlink predak outboxa i inboxa.
- Ažurirati immutable staging installer blob pin.

## 3. Granice

- Naslagano na PR #123 / ciklus 59; bez promjena na `main` i bez mergea.
- Samo izolirani path preflight, regresijski testovi, installer pin i evidencija.
- Ne mijenja se handoff protokol, task lifecycle, stabilni Bridge, ActivationConsumer ni desetominutna aktivacija.
- Preflight je obrambena provjera, ne race-free filesystem sandbox.
- Bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.

## 4. Verifikacija

- Bridge source commit: `872f06ff45faf5192c2ed2a564505c143cb7fdf3`.
- Bridge blob / staging installer pin: `403c556596e7d41a126781032929f5d7329ac58d`.
- Test commit s dvije nove regresije: `49af8733b4c91bb47f4f64fc324448573881916e`.
- Installer pin commit: `5782f1f056035ca20c84c6d6d35411e522ed7c8f`.
- Exact-head CI rezultat upisati tek nakon GitHub Actions provjere.
- Hosted CI ne dokazuje Lenovo runtime, stvarni GPT receipt round-trip ili desetominutnu aktivaciju.

**Status:** Draft; čeka exact-head CI.
