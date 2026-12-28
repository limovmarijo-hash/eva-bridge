# Projekt 2 — Decimal reduce-only context audit

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: PR #105, head `47c2bad20f56f0a60b1bbb0dbe91bf56f02396b8`
Radna grana: `research/project2-reduce-only-context-safe-2026-12-28`

## 1. Neovisni nalaz

Neovisni pregled funding replay v2 nakon PR-a #105 otkrio je da je provjera reduce-only prevelikog zatvaranja i dalje koristila Pythonov `abs(Decimal)`. Ta operacija poštuje aktivnu Decimal preciznost i može zaokružiti velike apsolutne vrijednosti prije usporedbe.

S reproducibilnim 30-znamenkastim pozicijskim iznosima i preciznošću 7, pozicija `999999999999999999999999999999.99` i preveliki reduce-only fill `-1000000000000000000000000000000.00` zaokružuju se na istu apsolutnu vrijednost. Stara provjera zato može propustiti preveliko zatvaranje i dopustiti preokret pozicije na `-0.01`.

## 2. Izolirana korekcija

- Zamijeniti kontekstno osjetljivi `abs(Decimal)` s kontekstno neovisnim `Decimal.copy_abs()` u reduce-only usporedbi.
- Dodati regresijski test s velikom pozicijom, prevelikim reduce-only fillom i Decimal preciznošću 7.
- Provjeriti da poziv ne mijenja callerov Decimal kontekst.

## 3. Granice

- Samo funding replay v2, pripadajući regresijski test/dokumentacija i ciljano proširenje workflowa za ovu naslaganu Draft granu.
- Naslagano na PR #105; nema promjena na `main`.
- PAPER-only istraživanje. Bez live naloga, stvarnih sredstava, API ključeva, promjene strategije ili stvarnog trgovanja.
- Ne mijenja se v1 replay ni povijesni rezultat.

## 4. Verifikacija

Kandidat se ne smatra potvrđenim dok Python 3.10–3.14 CI ne prođe na točnom završnom headu. Ovaj test dokazuje ispravnost rubnog slučaja, ali nije dokaz reconciliacije stvarnih povijesnih podataka ni profitabilnosti.

## 5. Sljedeći korak

Nakon CI-a provjeriti točan završni head i rezultate. Zadržati odvojenu evidencijsku granicu za lokalnu BTCUSDT/SOLUSDT povijesnu reconciliaciju.
