# Projekt 2 — ciklus 132: reset snapshot nije snapshot-gap dokaz

## Nalaz

Postojeći regresijski test potvrđuje da reset snapshot započinje novu update-ID epohu i ne povećava broj ne-reset snapshot-gap događaja. Međutim, nije izričito zaključavao dva povezana izlaza: ukupni broj preskočenih snapshot update-ID-jeva i zbirku forenzičkih konteksta.

## Izolirana promjena

U postojećem testu `test_update_id_reset_snapshot_establishes_new_comparison_epoch` dodane su provjere:
- `snapshot_update_ids_skipped == 0`;
- `snapshot_update_id_gap_contexts == []`.

Time se zaključava razlika između očekivanog resetiranja update-ID epohe i stvarnog ne-reset snapshot skoka. Ne mijenja se produkcijski replay kod, pragovi, strategija, naknade, slippage ili ponašanje trgovanja.

## Granice i sigurnost

PAPER/research test-only promjena. Nema live tradinga, računa, naloga, sredstava, tajni, plaćenih servisa, novih ovisnosti ili lokalnih Lenovo/EVA promjena. Naslagano na Project 2 ciklus 131; Draft/nespojeno; `main` ostaje nepromijenjen.

## Verifikacija

Potrebni su exact-head Python 3.10–3.14 i Windows CI. Do prolaska CI status je CI-unverified. Test ne tvrdi ništa o profitabilnosti ni trgovačkoj prednosti.
