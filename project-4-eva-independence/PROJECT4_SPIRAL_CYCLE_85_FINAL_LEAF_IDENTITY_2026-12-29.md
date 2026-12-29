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

## Verifikacija i granice
- Očekuje se da test ciklusa 84 sada potvrdi `imported == 0` i očuvanje zamjenskog sadržaja.
- Potrebni su exact-head Python 3.10–3.14 i Windows CI; do završetka ostaje kandidat, ne potvrđeno rješenje.
- Završna provjera sužava opisani prozor utrke, ali ne dokazuje race-free filesystem sandbox niti sprječava zamjenu koja bi se dogodila nakon posljednjeg očitanja.
- CI ne dokazuje Lenovo runtime, lokalnu instalaciju, stabilnu desetominutnu aktivaciju ni stvarni ChatGPT round-trip.
- Nema lokalne instalacije, konfiguracijskih promjena, aktivacije, novih ovisnosti, tajni, plaćenih servisa ili financijskih aktivnosti.

Draft only. Bez promjena na `main`, bez mergea i bez izmjena stabilnog runtimea.
