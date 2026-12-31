# Projekt 4 — Spiralni ciklus 74: cleanup nakon neuspjelog atomskog objavljivanja

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #145 / ciklus 73, koji je zatvorio sirovi descriptor ako `os.fdopen` ne uspije.

## 1. Neovisni cilj

Nakon uspješnog stvaranja, serijalizacije, flush-a i fsync-a privremene GPT response datoteke, Relay objavljuje finalni inbox zapis atomskim `os.replace`. Nedostajao je izravan regresijski test za slučaj kada samo završno atomsko objavljivanje baci `OSError`.

## 2. Izolirana promjena

- Dodan test koji dopušta stvarno stvaranje privremene datoteke i prolazak kroz fsync.
- Završni `os.replace` simulirano baca `OSError`.
- Test provjerava da je objavljivanje pokušano točno jednom, import nije prijavljen kao uspješan, privremena datoteka je uklonjena, finalni target nije stvoren i inbox ostaje prazan.
- Produkcijski Bridge kod, parser, installer, konfiguracija, aktivacija i stabilni runtime nisu mijenjani.

## 3. Granice

- Sintetički filesystem i mock Git; ne dokazuje race-free filesystem sandbox ni ponašanje na Lenovo računalu.
- Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

GitHub Actions run [52423344848](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52423344848) za točan završni PR head `2bbe82322eecb253ce4fde9feb6849c67b2c0e3a` završio je **SUCCESS, 6/6 jobs**: Python 3.10–3.14 i Windows PowerShell. Regresijski test za neuspjeh `os.replace` prošao je u Python matrici. Lokalni Lenovo runtime nije testiran.
