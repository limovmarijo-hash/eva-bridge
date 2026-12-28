# Projekt 4 — Spiralni sustav napretka Eve, ciklus 57

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 56 / PR #119, head `3ffa44cd917638504e037380fc447a0b0e0ebbe3`
Radna grana: `research/project4-handoff-publisher-path-guard-cycle57-2026-12-28`

## 1. Neovisni nalaz

Nakon zaštite `Relay.publish_result` u ciklusu 56, isti pregled je primijenjen na `Relay.publish_handoff_event`. Metoda je prije filesystem objave izravno koristila `event["event_id"]`, a direktorij `events` i predvidljiva `{event_id}.tmp` putanja nisu imali iste lokalne zaštite kao `results`. Izravni poziv metode također nije samostalno validirao cijeli handoff događaj.

## 2. Izolirana korekcija

- Validirati cijeli handoff događaj prije Git ili filesystem putanja.
- Odbiti symlink/junction `events` direktorij i provjeriti da je razriješeni direktorij neposredni potomak relay root-a.
- Odbiti symlink/junction na ciljnoj event datoteci.
- Zamijeniti predvidljivi `.tmp` naziv jedinstvenom atomskom datotekom koju stvara `tempfile.mkstemp`.
- Dodati regresije za neispravan event ID, direktorijski symlink, Windows junction i unaprijed postavljeni temp symlink.
- Ažurirati staging installer na immutable Bridge commit/blob koji sadrži zaštitu.

## 3. Granice

- Naslagano na PR #119; nema promjena na `main` i nema mergea.
- Samo handoff publisher, testovi, staging installer pin i ciklusna evidencija.
- Ne mijenjati stabilnu Bridge instalaciju, ActivationConsumer, desetominutnu aktivaciju ili postojeći Project 4 runtime.
- Bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.
- Projekt 2 ostaje PAPER-only.

## 4. Verifikacija

- Bridge source commit: `2633dcb89614c7ef64ee51405b0fab9143e372e8`.
- Bridge blob: `a6a33a989cf5aa481b9c81dcc00e7981f9d3ccdb`.
- Installer je pin-an na taj immutable commit/blob.
- Regresije provjeravaju da neispravan događaj ne dođe do Git/filesystem operacija, da se linked direktorij i linked ciljna datoteka odbiju te da unaprijed postavljeni temp symlink ne bude praćen.
- Završni code/test head: `5fb8f5dc5eba8bae1f64326a26bd2f47929ce50d`.
- GitHub Actions run [52400956952](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52400956952): **SUCCESS, 6/6 jobs**.
- Python 3.10–3.14: svih 330 Project 4 testova prošlo na svakoj verziji (7 postojećih platformskih preskakanja); CLI syntax checks prošli.
- Windows: `test_local_bridge.py` prošao 51/51 test; PowerShell 7 i Windows PowerShell 5.1 parsing prošli.
- Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; exact-head code/test CI uspješan; nema mergea.
