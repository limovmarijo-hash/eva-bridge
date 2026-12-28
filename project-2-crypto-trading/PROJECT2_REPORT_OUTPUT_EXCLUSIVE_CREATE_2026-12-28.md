# Project 2 — izvještaj: isključivo stvaranje izlazne datoteke

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project2-report-exclusive-output-2026-12-28`  
Nadovezuje se na Draft PR #49 i BTC22 dnevni Kline reconciler.

## Nalaz

CLI je prije pisanja provjeravao `Path.exists()`, a zatim koristio `write_text()`. To nije atomska zabrana prepisivanja: između provjere i otvaranja datoteka se može pojaviti, a dangling symlink može proći provjeru jer cilj ne postoji te preusmjeriti zapis.

## Izmjena

Izlazni JSON sada se stvara pomoću `os.open(O_CREAT | O_EXCL)`. Operacija atomski odbija postojeću završnu putanju, uključujući dangling symlink, bez otvaranja cilja kroz poveznicu. Izvještaj se zatim zapisuje kroz već otvoreni deskriptor i `fsync`.

## Regresije

- uspješno stvaranje nove JSON datoteke;
- odbijanje postojećeg izvještaja bez izmjene sadržaja;
- odbijanje dangling symlinka bez stvaranja datoteke na njegovu cilju.

## Granice

- Izmjena je izolirana, naslonjena na PR #49; nema spajanja u `main`.
- Ovo štiti završnu komponentu izlazne putanje. Ne tvrdi da uklanja sve moguće race uvjete u roditeljskim direktorijima.
- Sintetički testovi ne zamjenjuju stvarnu provjeru BTCUSDT 2026-12-22 raw-trades/Kline arhiva.
- Projekt 2 ostaje PAPER-only; nema stvarnog trgovanja, API ključeva ni financijskih transakcija.
- CI rezultat bit će zabilježen tek nakon provjere točnog commita.

