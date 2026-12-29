# Projekt 4 — Spiralni ciklus 85: završna provjera identiteta objavljenog inbox leaf-a

## Nalaz iz ciklusa 84
Exact-head CI run `52439411414` potvrdio je regresiju na oba neovisna okruženja:
- Python 3.12: 366 testova, jedan ciljani pad.
- Windows: 87 testova, jedan ciljani pad.
- U oba slučaja konkurentna zamjena leaf datoteke nakon prve provjere inode-a ostavila je zamjenski sadržaj na ciljnoj putanji, ali je importer vratio `1` umjesto `0`.
- Preostali poslovi prekinuti su nakon potvrđenog neuspjeha; ne prikazuju se kao prolazni.

## Izolirana korekcija
- Nakon provjere identiteta inbox roditelja, prije povećanja brojača, ponovno se očitava identitet objavljenog targeta pomoću `os.stat(..., follow_symlinks=False)`.
- Uvoz se ne broji ako target više ne pokazuje na inode privremene datoteke koju je ova operacija objavila.
- Konkurentni zamjenski sadržaj se ne briše.
- Staging installer blob pin osvježen je na točan izvorni blob `b82437c68905baf8914817095e12fb48e6fc9368`, a izvorni commit pin na `e1987e9245f86c15d49f72bd5c6f09ef3b89188e`.
- Postojeći test iz ciklusa 84 ostaje nepromijenjen i služi kao dokaz reprodukcije i prihvata korekcije.

## Exact-head verifikacija — 2026-12-29
- GitHub Actions run `52440480659`: **SUCCESS, 6/6 poslova** na točnom code/test headu `76362fd09e5de9478cc44f425bf30f4c7f06503f`.
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: svi unit-test i CLI compile poslovi SUCCESS.
- Python 3.14 izveo je 366 testova, svi prošli (7 platformskih skipova).
- Windows: `test_local_bridge.py` 87/87; dodatne suite 20, 27, 8 testova uspješne; staging installer source/blob pin test prošao.
- PowerShell 7 i Windows PowerShell 5.1 parsiranje: SUCCESS.

## Granice
- Ciklus 84 regresija sada prolazi: zamjenski leaf nije brojen kao uspješan import, a konkurentni sadržaj ostaje netaknut.
- Završna provjera sužava opisani prozor utrke, ali ne dokazuje race-free filesystem sandbox niti sprječava zamjenu koja bi se dogodila nakon posljednjeg očitanja.
- CI ne dokazuje Lenovo runtime, lokalnu instalaciju, stabilnu desetominutnu aktivaciju ni stvarni ChatGPT round-trip.
- Nema lokalne instalacije, konfiguracijskih promjena, aktivacije, novih ovisnosti, tajni, plaćenih servisa ili financijskih aktivnosti.

Draft only. Bez promjena na `main`, bez mergea i bez izmjena stabilnog runtimea.
