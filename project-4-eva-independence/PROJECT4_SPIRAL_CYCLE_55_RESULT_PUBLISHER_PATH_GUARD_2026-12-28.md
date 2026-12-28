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
- Promjena je ograničena na validaciju ulaza metode, dva regresijska testa i ovu evidenciju.
- Nema lokalne instalacije, ActivationConsumera, stabilnog Bridgea ili desetominutne aktivacije.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

CI mora proći na točnom završnom headu. Testovi trebaju dokazati odbijanje prije bilo kakve filesystem ili Git operacije. Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; čeka exact-head CI.
