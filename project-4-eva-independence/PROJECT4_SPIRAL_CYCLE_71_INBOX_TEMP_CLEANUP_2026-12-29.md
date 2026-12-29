# Projekt 4 — Spiralni ciklus 71: cleanup privremene GPT response datoteke

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #140 / ciklus 70, potvrđeni inbox fixturei i fail-closed preflight testovi.

## 1. Neovisni nalaz

`Relay.import_gpt_responses` nakon provjere receipt-a stvara privremenu datoteku, zapisuje i fsync-a sadržaj, a zatim ponovno provjerava finalni inbox target prije `os.replace`. Vanjska obrada `OSError` odbija import, a `finally` uklanja privremenu datoteku. Nedostajao je izravan test da se taj cleanup izvrši kada završna `Path.is_symlink()` metadata provjera baci `PermissionError` nakon što je temp datoteka već stvorena.

## 2. Izolirana promjena

- Dodan sintetički test koji dopušta početne target probe, a baca `PermissionError` na trećoj, završnoj target symlink provjeri.
- Test potvrđuje da je udaljeni receipt pročitan, temp datoteka stvarno stvorena, import odbijen i privremena datoteka uklonjena.
- Potvrđuje da finalni inbox target nije stvoren i da inbox nakon odbijanja ostaje prazan.
- Samo test, branch-specific CI trigger i ciklusna evidencija; bez produkcijskog koda, instalera, aktivacije ili stabilnog runtimea.

## 3. Granice

- Naslagano na PR #140 / ciklus 70.
- Sintetički filesystem i mock Git; ne dokazuje race-free sandbox ni Lenovo runtime.
- Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

- Exact PR head `6f84a582f175148c0addc795641b01b25c9c0200`: GitHub Actions run [52419930772](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52419930772) **SUCCESS, 6/6 jobs** — Python 3.10–3.14 i Windows PowerShell.
- Test potvrđuje da je receipt pročitan, temp datoteka stvorena, završna target probe odbila import i `finally` uklonio temp datoteku.
- Lokalni Lenovo runtime nije testiran.

**Status:** Draft razvojna grana; no merge to main.
