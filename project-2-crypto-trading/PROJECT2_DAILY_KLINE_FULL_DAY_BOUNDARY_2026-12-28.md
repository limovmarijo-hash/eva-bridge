# Project 2 — Spiralni sustav provjere, dnevni Kline granica

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project2-full-day-kline-boundary-2026-12-28`  
Nadovezuje se na Draft PR #47.

## Nalaz

Pregled dnevnog Kline parsera pokazao je da je provjeravao početak UTC dana, ali je dopuštao bilo koji close timestamp unutar tog dana. To nije dovoljno za dokaz da ulaz predstavlja potpunu 1d svijeću.

## Izmjena

Parser sada zahtijeva točan dnevni interval: `open_time == 00:00:00.000 UTC` i `close_time == 23:59:59.999 UTC` za traženi datum. Dodan je sintetički test koji pomiče close time jednu milisekundu ranije i očekuje odbijanje ulaza.

## Granice

- Izmjena je izolirana i naslonjena na PR #47; ne mijenja `main`.
- Test je sintetički. Ne dokazuje da je lokalni BTCUSDT Kline ZIP preuzet niti da se stvarni raw-trades kandidat podudara.
- Stvarno usklađivanje BTC22 i dalje čeka lokalni staging pristup već potvrđenom raw ZIP-u i odgovarajućem Kline ZIP-u.
- Projekt 2 ostaje PAPER-only; nema stvarnog trgovanja ni financijskih transakcija.
