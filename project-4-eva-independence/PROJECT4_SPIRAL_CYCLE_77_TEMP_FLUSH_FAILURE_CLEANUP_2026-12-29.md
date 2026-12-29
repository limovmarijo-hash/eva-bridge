# Projekt 4 — Spiralni sustav napretka Eve, ciklus 77

## Neovisni nalaz
Ciklus 76 pokriva neuspjeh `write()` tijekom serijalizacije. Sljedeća zasebna operacija u istoj privremenoj datotečnoj transakciji jest `flush()`, prije `fsync()` i atomskog objavljivanja. Potrebna je izravna regresija kako bismo potvrdili da se nakon neuspjeha flush-a ne ostavlja privremena datoteka niti se stvara konačni inbox odgovor.

## Izolirana promjena
- Dodan test s omotačem stvarnog privremenog file handlea: zapis prolazi, a prvi `flush()` namjerno podiže `OSError`.
- Test potvrđuje da je `write()` doista pozvan, `flush()` pozvan jednom, import vraća nulu, privremena datoteka je uklonjena, konačni target ne postoji i inbox ostaje prazan.
- Nema promjena produkcijskog Bridge koda, parsera, instalera, konfiguracije ili aktivacije.

## Verifikacija
CI za točan završni head čeka pokretanje i pregled. Uspjeh se neće proglasiti prije provjere svih Python verzija, Windows testa i loga s izvođenjem novog regresijskog testa.

## Granice
Test-only, sintetički filesystem i mock Git. Ne dokazuje Lenovo runtime, lokalni Bridge dispatch, stvarnu desetominutnu ChatGPT aktivaciju ni race-free filesystem sandbox. Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
