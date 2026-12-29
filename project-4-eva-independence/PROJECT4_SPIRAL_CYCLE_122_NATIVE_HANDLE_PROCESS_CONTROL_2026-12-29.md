# Projekt 4 — Spiralni sustav napretka Eve, ciklus 122

Datum: 2026-12-29  
Polazna točka: PR #303 / ciklus 121, koji čuva primarnu pogrešku pretvorbe native Windows handlea u CRT descriptor.

## Usko područje ciklusa

Ciklus 121 već testira da sekundarna obična `BaseException` iz `CloseHandle` ne prikrije primarni `OSError` iz `msvcrt.open_osfhandle`. Implementacija također izričito prosljeđuje `KeyboardInterrupt`, `SystemExit` i `GeneratorExit`, ali ta tri procesa-kontrolna slučaja nisu bila izravno pokrivena na upravo toj pre-transfer grani.

## Promjena

Dodana je Windows-only regresija koja zasebno provjerava sva tri procesa-kontrolna izuzetka tijekom zatvaranja native handlea nakon neuspjeha pretvorbe.

Za svaki slučaj zahtijeva:
- iznimka procesa-kontrole izlazi iz funkcije i ne biva potisnuta;
- `CloseHandle` poziva se točno jednom;
- privatna privremena datoteka ostaje prisutna i neizmijenjena;
- test uklanja samo vlastitu privremenu datoteku nakon provjere.

Nije promijenjen produkcijski kod. Nisu promijenjeni handle ownership, access/share flags, identitetska provjera ni objava odgovora.

## Spiralna provjera

Ovaj ciklus zatvara testnu prazninu uz već postojeću korekciju ciklusa 121. Ne ponavlja cikluse 119–121 niti ponovno izvodi njihove odvojene regresije kao novu funkcionalnost. Prihvatni kriterij je Python 3.10–3.14, Windows izvršavanje cijelog response-temp skupa i izričit prolaz novog testa.

## Zaštitne granice

- Draft only; bez mergea u `main`.
- Bez lokalne Lenovo instalacije ili promjene stabilnog Bridgea, aktivacije, Task Schedulera, baza ili modela.
- Bez promjene produkcijskog koda, novih ovisnosti, plaćenih servisa ili tajni.
- CI nije dokaz stvarnog ponašanja lokalnog Lenovo runtimea.

## Status

Testna dopuna i workflow dodani su na izoliranu granu. Uspjeh se neće proglasiti prije provjere točnog HEAD-a, svih CI poslova i Windows loga.
