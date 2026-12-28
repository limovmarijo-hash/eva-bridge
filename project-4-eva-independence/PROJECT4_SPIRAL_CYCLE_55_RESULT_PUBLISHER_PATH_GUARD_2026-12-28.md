# Projekt 4 — Spiralni sustav napretka Eve, ciklus 55

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 54 / PR #117, head `69a05e1c4fef5625f24e2cbb29212130790ee2b0`
Radna grana: `research/project4-result-publisher-path-guard-cycle55-2026-12-28`

## 1. Neovisni nalaz

Pregled javno pozivljive metode `Relay.publish_result` pokazao je da je task ID izravno ugrađen u putanju `results/{task_id}.json` bez lokalne provjere formata. Trenutačni poller prije poziva filtrira task putanje na 32 mala heksadecimalna znaka, ali metoda sama nije sigurna kao samostalna granica: izravan poziv s vrijednošću poput `../escape` može konstruirati putanju izvan direktorija rezultata.

## 2. Izolirana korekcija

- Provjeriti da je task ID string koji točno odgovara `[a-f0-9]{32}` prije stvaranja direktorija ili putanje.
- Odbiti ne-dictionary rezultat.
- Odbiti rezultat čiji `task_id` nije jednak argumentu metode.
- Dodati regresije koje potvrđuju da se pri odbijanju ne stvara direktorij/datoteka i ne poziva Git.
- Zadržati postojeće ponašanje objave i fallbacka za valjane rezultate.

## 3. Granice

- Naslagano na PR #117; nema promjena na `main` i nema mergea.
- Promjena obuhvaća validaciju ulaza metode, dva regresijska testa, immutable staging installer source-commit/blob pin i ovu evidenciju.
- Nema lokalne instalacije, ActivationConsumera, stabilnog Bridgea ili desetominutne aktivacije.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

Prvi CI pokušaj na headu `ab34e9a4bc499049082b46172ae306ccfc9864b8` otkrio je zastarjeli installer blob pin (`f8149218...`) nakon izmjene Bridgea. Pin je ažuriran na immutable source commit `3d3eb4bd20c33f8b41d4fafa3ea2e213fbdb5bf9` i novi blob `8c8e80f9f7a5bf3fcc9ddb474a0a5a2af39fb65a`. Potreban je novi exact-head CI. Testovi trebaju dokazati odbijanje prije filesystem/Git operacije i da installer pin odgovara stvarnom Bridge blobu. Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; installer pin je ispravljen, čeka ponovljeni exact-head CI.
