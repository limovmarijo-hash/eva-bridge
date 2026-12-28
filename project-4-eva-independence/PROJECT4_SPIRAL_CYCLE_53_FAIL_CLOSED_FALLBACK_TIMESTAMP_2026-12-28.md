# Projekt 4 — Spiralni sustav napretka Eve, ciklus 53

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 52 / PR #115, head `ddacdc75cf64478755677289530b92f068b5c8e7`
Radna grana: `research/project4-fail-closed-fallback-timestamp-cycle53-2026-12-28`

## 1. Neovisni nalaz

Ciklus 52 ispravno čuva izvorni `completed_at` kada je timestamp valjan. Ako je timestamp nevaljan ili nedostaje, Bridge koristi trenutačno UTC vrijeme. To je fail-closed ponašanje: Bridge ne izmišlja ranije vrijeme dovršetka. Ako je task u međuvremenu istekao, staging relay odbija fallback `result_too_large` s `result_timestamp_out_of_range`, umjesto da pogrešku prihvati kao valjanu terminalnu potvrdu.

Ovaj ciklus provjerava tu sigurnosnu granicu; ne mijenja runtime kod ni instalacijski pin.

## 2. Izolirana regresija

- Kreirati valjan v2 task s kratkim rokom trajanja.
- Predati prevelik uspješan rezultat s nevaljanim `completed_at` nakon isteka taska.
- Provjeriti da Bridge fallback koristi stvarno vrijeme fallbacka, a ne lažno raniji timestamp.
- Provjeriti da staging relay odbija takav rezultat kao `result_timestamp_out_of_range`.
- Zadržati postojeće cycle 51/52 round-trip testove.

## 3. Granice

- Draft grana naslagana na PR #115; nema promjena na `main` i nema mergea.
- Samo regresijski test i ciklusna evidencija; bez produkcijskog koda, staging installera ili stabilnog runtimea.
- Bez lokalne instalacije, ActivationConsumera ili desetominutne aktivacije.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

CI treba proći na točnom završnom headu. Test dokazuje da se nevaljani izvorni timestamp ne pretvara u lažno pravovremeni rezultat. Očekivano odbijanje nakon isteka je namjerno fail-closed ponašanje, a ne uspješna obrada taska.

Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; čeka exact-head CI.
