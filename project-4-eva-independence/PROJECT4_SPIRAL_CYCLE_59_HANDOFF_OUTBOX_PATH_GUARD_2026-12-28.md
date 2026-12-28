# Projekt 4 — Spiralni sustav napretka Eve, ciklus 59

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 58 / PR #122, head `a8c6846c60d53041b7ff4b44c9835802c2f2e8e3`
Radna grana: `research/project4-handoff-outbox-path-guard-cycle59-2026-12-28`

## 1. Neovisni nalaz

Pregled `Relay.flush_handoff_outbox` pokazao je da outbox direktorij i pojedinačne JSON datoteke nisu provjeravali symlink/junction preusmjeravanja. Metoda je nakon objave brisala izvorni outbox file; zato bi linked outbox mogao čitati i uklanjati sadržaj izvan predviđenog direktorija. Dodatno, datoteka se mogla zamijeniti između čitanja i brisanja.

## 2. Izolirana korekcija

- Odbiti symlink/junction outbox direktorij i provjeriti njegovu razriješenu lokaciju.
- Odbiti linked, nedatotečne ili preusmjerene JSON stavke prije čitanja.
- Nakon objave ponovno provjeriti stavku i usporediti `lstat` identitet/veličinu/vrijeme izmjene prije brisanja.
- Ako se datoteka promijenila tijekom objave, ostaviti je na čekanju umjesto brisanja.
- Dodati regresije za valjan publish/remove, direktorijski symlink, junction, file symlink i promjenu datoteke tijekom objave.
- Ažurirati staging installer na immutable Bridge commit/blob.

## 3. Granice

- Naslagano na PR #122; nema promjena na `main` i nema mergea.
- Samo handoff outbox preflight/acknowledgement, testovi, installer pin i evidencija.
- Ne mijenjati handoff protokol, stabilni Bridge, ActivationConsumer ili desetominutnu aktivaciju.
- Bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.

## 4. Verifikacija

- Bridge source commit: `ed58ca4a99199f31c10046be37a49e0e3d9a25b9`.
- Bridge blob: `1ab880a1dbcab1f5d428a834665ee44e97f193ec`.
- Installer je pin-an na taj immutable commit/blob.
- Testovi provjeravaju valjan publish/remove, linked outbox/file odbijanje i očuvanje izmijenjene stavke nakon publish pokušaja.
- Završni code/test head: `9e270f9aadd341fc29101e8c950f52f8fbe6e535`.
- GitHub Actions run [52401451457](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52401451457): **SUCCESS, 6/6 jobs**.
- Python 3.10–3.14: svih 341 Project 4 testova prošlo na svakoj verziji (7 postojećih platformski uvjetovanih preskakanja); CLI syntax checks prošli.
- Windows: `test_local_bridge.py` prošao 62/62 testa; PowerShell 7 i Windows PowerShell 5.1 parsing prošli.
- Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; exact-head code/test CI uspješan; nema mergea.
