# Projekt 2 — audit podudarnosti CSV neutralizacije i repozitorijskog izvora

Datum: 2026-12-28 (Europe/Zagreb)
Vrsta: read-only provjera provenijencije; bez promjene produkcijskog koda, bez lokalne instalacije i bez stvarnih podataka.

## Sažetak nalaza

Dokumentacija na grani `research/project2-other-income-pilot-2026-12-28` opisuje v2 CSV formula-neutralizaciju (apostrof/prefiks za rizična tekstualna polja, evidenciju neutraliziranih polja i SHA-256 izvornika/vrijednosti) te navodi uspješne lokalne Bridge provjere, uključujući BOM/NBSP slučajeve.

Međutim, trenutačni Git sadržaj izvršne datoteke i testova na provjerenim granama ne potvrđuje tu implementaciju:

- `project-2-crypto-trading/other_income_csv_pilot_demo.py` na granama `research/project2-other-income-pilot-2026-12-28`, `research/project2-evidence-and-other-income-2026-12-27` i `research/project2-csv-xlsx-injection-tests-2026-12-28` ima isti blob SHA `ea3cce6d6f6608b6532d659772754ba8813e1076`.
- Pregled cijelog sadržaja tog izvora ne nalazi funkciju ni put izvođenja koji neutralizira CSV formula-prefikse; `process_csv` zapisuje očišćena tekstualna polja izravno u CSV. XLSX izvoz eksplicitno pohranjuje tekst kao tekst, ali to ne štiti CSV otvoren u proračunskoj tablici.
- Testna datoteka na `research/project2-csv-xlsx-injection-tests-2026-12-28` ima blob SHA `075021886f08a6930592d206373bb4885ed7ea1b`. Njezini formula-payload testovi izričito potvrđuju da kanonski CSV čuva izvorni tekst i nije proglašen sigurnim; testovi zatim provjeravaju XLSX ćelije kao tekst. Ne testiraju CSV neutralizaciju.
- Testna datoteka na `research/project2-other-income-pilot-2026-12-28` ima stariji blob SHA `23292d344b5d067ae68f23669df0a0cc0d335731` i također nema testove neutralizacije.
- Sigurnosna napomena `OTHER_INCOME_CSV_FORMULA_INJECTION_SAFETY_NOTE_2026-12-28.md` s blob SHA `c87c82fd9dffbb8539a680584ecd30453124dec3` ispravno kaže da CSV nije siguran za izravno otvaranje i da neutralizaciju treba implementirati prije isporuke.

## Tumačenje

Ovo je provenijencijska razlika između zapisa o lokalnom Bridge izvršavanju i trenutačno dostupnog Git izvora. Ne dokazuje da lokalna izmjena nikada nije postojala; dokazuje da je ne možemo reproducirati iz pregledanih grana/commitova. Lokalni Bridge task ID-jevi i izvještaji sami po sebi ne zamjenjuju izvorni kod, testni diff i pinani commit.

Zato se ne smije tvrditi da je Git verzija CSV izvoza formula-sigurna niti da je CSV pilot spreman za stvarne klijentske podatke. XLSX testovi potvrđuju samo tip ćelija u openpyxl-u, ne Excel/LibreOffice round-trip.

## Siguran sljedeći korak

1. Sačuvati kanonski CSV bez izmjena i bez tvrdnje da je siguran za proračunske tablice.
2. U zasebnoj grani implementirati zaseban spreadsheet-facing CSV izvoz, tako da se kanonski izvor ne prepisuje.
3. Dodati regresije za =, +, -, @, početne razmake, tab/CR/LF, full-width prefikse, NBSP i BOM; zasebno dokazati da valjani negativni numerički iznosi ostaju brojevi.
4. U izlazu ili pratećem dnevniku sačuvati sljedivost transformacije i SHA-256 izvornog sadržaja.
5. Pokrenuti CI i pregledati točan diff; zatim ponoviti lokalni Bridge test na istom pinanom commitu i provjeriti Excel/LibreOffice import kada aplikacija bude dostupna.

Do prolaska tih kontrola: sintetički podaci i istraživački rad בלבד; bez stvarnih klijentskih datoteka, bez isporuke i bez tvrdnje o sigurnosti CSV-a.
