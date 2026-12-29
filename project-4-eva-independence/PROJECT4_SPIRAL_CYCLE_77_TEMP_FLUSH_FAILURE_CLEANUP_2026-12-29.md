# Projekt 4 — Spiralni sustav napretka Eve, ciklus 77

## Neovisni nalaz
Ciklus 76 pokriva neuspjeh `write()` tijekom serijalizacije. Sljedeća zasebna operacija u istoj privremenoj datotečnoj transakciji jest `flush()`, prije `fsync()` i atomskog objavljivanja. Potrebna je izravna regresija kako bismo potvrdili da se nakon neuspjeha flush-a ne ostavlja privremena datoteka niti se stvara konačni inbox odgovor.

## Izolirana promjena
- Dodan test s omotačem stvarnog privremenog file handlea: zapis prolazi, a prvi `flush()` namjerno podiže `OSError`.
- Test potvrđuje da je `write()` doista pozvan, `flush()` pozvan jednom, import vraća nulu, privremena datoteka je uklonjena, konačni target ne postoji i inbox ostaje prazan.
- Nema promjena produkcijskog Bridge koda, parsera, instalera, konfiguracije ili aktivacije.

## Verifikacija
- Code/test head: `3f38d44a599b07d6e56407312d48c92987ccdd43`.
- GitHub Actions PR run [52427275043](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52427275043): **SUCCESS, 6/6 jobs** — Python 3.10–3.14 and Windows.
- Python 3.10 job: all 360 Project 4 tests passed; the new flush-failure regression executed and passed.
- Windows job: all 81 `test_local_bridge.py` tests passed; the new flush-failure regression executed and passed. Windows PowerShell 7 and Windows PowerShell 5.1 syntax checks passed.
- The new test's log confirms the expected fail-closed rejection, followed by `ok`; the assertions verify the temporary file is removed and no final inbox target is published.
- Hosted CI verifies the synthetic test only; it does not prove Lenovo runtime, local Bridge dispatch, actual ten-minute ChatGPT activation or race-free filesystem sandbox.

## Granice
Test-only, sintetički filesystem i mock Git. Ne dokazuje Lenovo runtime, lokalni Bridge dispatch, stvarnu desetominutnu ChatGPT aktivaciju ni race-free filesystem sandbox. Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.


## Granice
Test-only, sintetički filesystem i mock Git. Ne dokazuje Lenovo runtime, lokalni Bridge dispatch, stvarnu desetominutnu ChatGPT aktivaciju ni race-free filesystem sandbox. Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
