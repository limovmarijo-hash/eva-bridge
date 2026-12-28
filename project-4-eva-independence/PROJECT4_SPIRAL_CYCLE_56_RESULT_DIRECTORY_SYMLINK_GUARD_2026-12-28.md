# Projekt 4 — Spiralni sustav napretka Eve, ciklus 56

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 55 / PR #118, head `cf820aad6b971dd80548563cfbe336bd9e93ce5e`
Radna grana: `research/project4-result-directory-symlink-guard-cycle56-2026-12-28`

## 1. Neovisni nalaz

Ciklus 55 zatvorio je kontrolu task ID-a prije konstruiranja putanje rezultata. Pregled iste metode `Relay.publish_result` pokazao je dvije preostale granice filesystema:
- direktorij `results` mogao bi biti symlink ili Windows junction prema lokaciji izvan relay repozitorija;
- predvidljiva privremena putanja `{task_id}.tmp` mogla bi biti unaprijed postavljen symlink, a `write_text` bi slijedio tu vezu.

To su lokalne granice objave; ne zahtijevaju promjenu protokola, task sheme, strategije, stabilnog Bridgea ili aktivacijskog toka.

## 2. Izolirana korekcija

- Odbiti symlink/junction `results` direktorij i provjeriti da je razriješeni direktorij neposredni potomak relay root-a.
- Zadržati provjeru prije filesystem/Git objave.
- Zamijeniti predvidljivu `.tmp` datoteku jedinstvenom atomskom datotekom koju stvara `tempfile.mkstemp` unutar provjerenog direktorija.
- Dodati regresije za direktorijski symlink, Windows junction detekciju i unaprijed postavljen privremeni symlink.
- Pokrenuti `test_local_bridge.py` i na Windows CI runneru, uz postojeće testove.
- Ažurirati staging installer na immutable Bridge commit/blob koji sadrži zaštitu.

## 3. Granice

- Naslagano na PR #118; nema promjena na `main` i nema mergea.
- Samo Bridgeova objava rezultata, pripadajući testovi, Windows CI pokrivenost, staging installer pin i ova evidencija.
- Ne mijenjati stabilnu Bridge instalaciju, ActivationConsumer, desetominutnu aktivaciju ili lokalni staging runtime.
- Bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.
- Projekt 2 ostaje PAPER-only.

## 4. Verifikacija

- Bridge source commit: `9dc7fa2b8d6d2802dc9d16412476ada9b5254923`.
- Bridge blob: `8ec0473376a66c6acf896a76d3571cf6d9ae7ad0`.
- Installer je pin-an na taj immutable commit/blob.
- Regresije provjeravaju da symlink/junction odbijanje ne poziva Git i ne piše izvan relay root-a; predpostavljeni temp symlink ne smije biti praćen ni izmijenjen.
- Exact-head CI rezultat upisati tek nakon GitHub Actions provjere. Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; čeka exact-head CI i neovisnu provjeru završnog head-a.
