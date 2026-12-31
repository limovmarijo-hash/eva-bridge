# Projekt 4 — Spiralni sustav napretka Eve, ciklus 301

Datum: 2026-12-31 (Europe/Zagreb)

Polazna grana: `spiral/project4-cycle299-post-stash-failure-cycle300-2026-12-31` (Spiral ciklus 300, PR #647).

## 1. Cilj ciklusa
Ispraviti testne podatke u regresiji ciklusa 300. Šest string literala sadržavalo je dvostruko escapirani `\\n`, pa su privremene Git datoteke sadržavale dva znaka (obrnuta kosa crta i n), a ne stvarne završetke redaka.

## 2. Izolirana korekcija
- Zamijeniti tih šest literala s ispravnim Python `\n` escapeom, koji pri izvođenju stvara stvarni novi redak.
- U recovery stashu i oba prethodna stasha izričito provjeriti sadržaj zajedno sa završnim novim retkom.
- Zadržati isti scenarij pogreške nakon uspješnog stvaranja recovery stasha; ne mijenjati produkcijski kod.

## 3. Granice
Test-only. Bez stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti. Nema promjene produkcijskog koda.

## 4. Provjera
Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen, naslonjen na ciklus 300 (#647), ne na main. Nema mergea u main.
