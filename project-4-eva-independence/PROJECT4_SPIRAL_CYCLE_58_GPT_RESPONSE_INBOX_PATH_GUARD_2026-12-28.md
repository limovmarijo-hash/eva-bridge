# Projekt 4 — Spiralni sustav napretka Eve, ciklus 58

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 57 / PR #121, head `2462ed02846779c854b9e7d1ef251fd7b8b2f593`
Radna grana: `research/project4-gpt-response-inbox-path-guard-cycle58-2026-12-28`

## 1. Neovisni nalaz

Pregled `Relay.import_gpt_responses` pokazao je da se lokalni GPT response inbox, njegov `processed` poddirektorij i ciljne receipt datoteke koriste prije provjere symlink/junction granica. Posebno, linked inbox direktorij mogao bi preusmjeriti atomic temp write izvan predviđenog inboxa. Linked targeti također mogu izazvati tiho preskakanje ili čitanje izvan očekivanog prostora.

## 2. Izolirana korekcija

- Odbiti symlink/junction inbox direktorij prije provjere ciljanih datoteka.
- Odbiti symlink/junction `processed` direktorij i obrađenu receipt putanju.
- Odbiti symlink/junction aktivnu receipt ciljnu datoteku prije čitanja ili zamjene.
- Ponovno provjeriti inbox i cilj nakon stvaranja direktorija i neposredno prije završnog čitanja/zamjene.
- Sačuvati postojeći jedinstveni `tempfile.mkstemp` i atomsku objavu.
- Dodati regresije za validan response round-trip, inbox symlink/junction, processed symlink i active/processed target symlink.
- Ažurirati staging installer na immutable Bridge commit/blob.

## 3. Granice

- Naslagano na PR #121; nema promjena na `main` i nema mergea.
- Samo lokalni response import path guard, testovi, installer pin i evidencija.
- Ne mijenjati GPT response protokol, hash provjeru, thread/correlation validaciju ili ActivationConsumer.
- Bez lokalne instalacije, stabilnog Bridgea ili desetominutne aktivacije.
- Bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.

## 4. Verifikacija

- Bridge source commit: `f3542fe6f8815bded1864bc4be7d848bbe812218`.
- Bridge blob: `2bd9b829d698f5997cb629b378b1d4b1ed0243bb`.
- Installer je pin-an na taj immutable commit/blob.
- Testovi uključuju uspješan sintetički import i pokušaje preusmjeravanja inbox/processed/receipt putanja.
- Završni code/test head: `cf304afd8f076063e3546e6d723d7d5d7c30bc1e`.
- GitHub Actions run [52401261557](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52401261557): **SUCCESS, 6/6 jobs**.
- Python 3.10–3.14: svih 336 Project 4 testova prošlo na svakoj verziji (7 postojećih platformski uvjetovanih preskakanja); CLI syntax checks prošli.
- Windows: `test_local_bridge.py` prošao 57/57 testova; PowerShell 7 i Windows PowerShell 5.1 parsing prošli.
- Hosted CI ne dokazuje Lenovo round-trip ili stvarnu ChatGPT aktivaciju.

**Status:** Draft; exact-head code/test CI uspješan; nema mergea.
