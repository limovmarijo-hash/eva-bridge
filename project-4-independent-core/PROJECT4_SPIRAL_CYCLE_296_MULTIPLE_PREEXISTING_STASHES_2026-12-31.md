# Projekt 4 — Spiralni sustav napretka Eve, ciklus 296

Datum: 2026-12-31 (Europe/Zagreb)
Polazni commit: `e57354d76d5278f2007ed1a72aa25a43460e9ea9` (PR #637, ciklus 295)
Radna grana: `spiral/project4-cycle295-multiple-preexisting-stashes-cycle296-2026-12-31`

## 1. Cilj ciklusa
Proširiti ciklus 295: provjeriti da retry objave receipt-a čuva više prethodno postojećih, međusobno neovisnih Git stash-eva, a uklanja samo stash koji je sam stvorio za retry.

## 2. Regresijski test
Test koristi privremeni lokalni i bare Git repozitorij. Prije retryja stvara dva zasebna stash-a, bilježi njihove SHA vrijednosti, zatim priprema staged i untracked rad. Prvi push se kontrolirano odbija; nakon uspješnog oporavka i drugog push-a provjerava se da su oba izvorna stash-a ostala u istom redoslijedu i s istim identitetima, staged/untracked rad je vraćen, a receipt objavljen na testni remote.

## 3. Granice
Test-only. Nema promjena produkcijskog koda. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA automatizacije, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili ovisnosti.

## 4. Provjera
Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen; temelji se na ciklusu 295 (#637), ne na `main`. Nema mergea u `main`.
