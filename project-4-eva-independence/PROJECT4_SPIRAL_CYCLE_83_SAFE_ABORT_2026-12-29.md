# Projekt 4 — Spiralni ciklus 83: siguran prekid bez brisanja kroz zamijenjeni inbox

## Nalaz iz ciklusa 82

Ciklus 82 reproducirao je da provjera inode identiteta pa naknadni `Path.unlink()` nije sigurna: konkurentni zapisivač može zamijeniti leaf između provjere i brisanja. Na Windowsu i Pythonu 3.14 regresija je dokazala uklanjanje konkurentnog sadržaja.

## Izolirana korekcija

- Nakon detekcije zamjene inbox roditelja više se ne pokušava brisati objavljeni target preko putanje.
- Import se prekida fail-closed s `unsafe_response_inbox`.
- Čisti se samo privatni privremeni naziv koji je stvorio ovaj import u stabilnom roditeljskom direktoriju.
- Objavljeni target u putanji čiji identitet više nije pouzdan ostaje netaknut. To može ostaviti izolirani artefakt; sigurnije je nego riskirati brisanje tuđeg sadržaja.
- Ažurirana je regresija ciklusa 81 da provjerava očuvanje artefakta nakon parent-swap scenarija.
- Ciklus 82 test sada zamjenjuje leaf odmah nakon identitetskog očitanja i potvrđuje da konkurentni sadržaj ostaje sačuvan.

## Verifikacija

Ciklus 83 je implementacijski kandidat. Potrebni su exact-head GitHub Actions rezultati na svim Python verzijama i Windowsu prije proglašenja uspjeha. CI ne dokazuje Lenovo runtime niti race-free filesystem sandbox.

## Granice

Samo izolirana istraživačka grana i Draft PR, naslonjen na ciklus 82. Bez promjena na `main`, bez mergea, lokalne instalacije, aktivacije ili stabilnog runtimea. Bez novih ovisnosti, tajni, plaćenih servisa ili financijskih aktivnosti.
