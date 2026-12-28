# Projekt 4 — Spiralni sustav napretka Eve, ciklus 51

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 50 / PR #113, head `e395a73edda812ad777b687841c53c99eb0b893f`
Radna grana: `research/project4-bridge-result-contract-roundtrip-cycle51-2026-12-28`

## 1. Neovisni nalaz

Ciklus 50 zatvorio je pojedinačne granice veličine na obje strane: lokalni Bridge zamjenjuje prevelik proizvedeni rezultat kompaktnom terminalnom pogreškom `result_too_large`, a staging relay odbija pohranjeni JSON rezultat veći od 3.000.000 UTF-8 bajtova prije dekodiranja.

Preostala korisna provjera nije još jedna izolirana provjera limita, nego izravna kompatibilnost proizvođača i potrošača: može li točno fallback tijelo koje Bridge objavi biti prihvaćeno kao terminalna pogreška kroz stvarni staging relay validator?

## 2. Izolirana dopuna

Dodana je integracijska regresija koja:
- predaje valjan v2 task staging relayu;
- poziva stvarni `LocalBridgeRelay.publish_result` s uspješnim rezultatom koji prelazi 3.000.000 UTF-8 bajtova zbog višebajtnog znaka €;
- čita stvarno zapisani JSON s diska, provjerava da je unutar granice i prosljeđuje ga staging relay potrošaču;
- potvrđuje da je rezultat klasificiran kao terminalni `error` s kodom `result_too_large`, a ne kao uspjeh, queued ili timeout.

Promjena je samo novi test i ova evidencija. Produkcijski Bridge, staging relay, instalacijski skripti, ActivationConsumer, stabilni runtime i postojeća aktivacija nisu mijenjani.

## 3. Granice

- Nova grana je naslagana na točan head PR-a #113.
- Bez promjena na `main`, bez mergea i bez lokalne instalacije.
- Bez promjena lokalnih baza, modela, Task Schedulera, Chrome/UIA ili desetominutne aktivacije.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

- Integracijski test je dodan u `tests/` i automatski ulazi u postojeći `unittest discover -s tests` CI korak.
- Rezultat se ne smatra potvrđenim dok GitHub Actions ne prođe na točnom završnom headu.
- Hosted test potvrđuje producer/consumer ugovor uz lokalni privremeni filesystem i lažni Git transport; ne dokazuje stvarni Lenovo relay round-trip ili ChatGPT aktivaciju.

## 5. Sljedeći korak

Pokrenuti CI na točnom PR headu. Ako prođe, zadržati Draft i provesti sljedeći neovisni audit samo ako se pronađe nova konkretna protokolna razlika. Ne instalirati staging kod na Lenovo samo na temelju hosted CI-a.
