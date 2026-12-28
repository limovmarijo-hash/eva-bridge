# Projekt 2 — neovisna Decimal agregacijska provjera, 2026-12-28

Polazna grana: `research/project2-csv-decimal-precision-guard-2026-12-28`  
Polazni commit: `c309621cef1af776bfd57f8552bcf3c485dffd42`  
Radna grana: `research/project2-csv-exact-decimal-aggregation-2026-12-28`

## Nalaz

Neovisni pregled PR #92 otkrio je da je parser sada ispravno pretvarao preveliki pojedinačni iznos u redni CSV problem, ali je agregacija više pojedinačno valjanih velikih iznosa i dalje koristila zadani Decimal kontekst (preciznost 28). To je moglo tiho zaokružiti zbroj i izgubiti cent(e), iako svaki red zasebno prolazi provjeru.

Minimalni reproducibilni primjer:
- pojedinačni iznos: `99999999999999999999999999.99`
- točan zbroj dvaju redova: `199999999999999999999999999.98`
- zadani Decimal kontekst davao je `200000000000000000000000000.00` pri formatiranju — razlika 0,02 EUR.

To je računovodstvena točnost softvera, ne rezultat trgovanja ili prihod.

## Izolirani popravak

- Dodan je `_add_money_exact`, koji radi zbrajanje u lokalnom Decimal kontekstu bez mijenjanja globalnog konteksta procesa.
- Preciznost se računa konzervativno iz najveće duljine ulazne datoteke. Broj CSV redova ne može biti veći od broja ulaznih bajtova; svaki pojedinačno prihvaćen iznos ima najviše 28 značajnih znamenki.
- Ista točna funkcija koristi se za ukupni zbroj, mjesečne zbrojeve i zbrojeve kategorija.
- Dodan je end-to-end regresijski test s dva velika, pojedinačno valjana iznosa koji provjerava točnost na cent.

## Granice

- Samo sintetički CSV podaci.
- Nema stvarnih klijenata, poslovnih knjiga, poreznih zaključaka ni produkcijske spremnosti.
- Nema promjena trading strategija, tržišnih podataka, PAPER rezultata ili financijskih pretpostavki.
- PAPER-only ostaje nepromijenjen; nema stvarnih sredstava, live naloga, plaćenih servisa ili API pretplata.
- Grana je izolirana i naslagana na PR #92; nema promjena na `main`.

## Verifikacija

Promjene koda i regresijski test dodani su na granu. CI i testovi na GitHub runnerima još trebaju potvrditi točan završni commit prije nego što se ovaj popravak proglasi uspješnim.

## Sljedeći korak

Pokrenuti CI na točnom headu, pregledati sve Python/Windows/LibreOffice poslove i zatim neovisno provjeriti da izračun ukupnih, mjesečnih i kategorijskih iznosa ostaje točan za više redova. Ne koristiti stvarne podatke dok pilot ne prođe zasebnu sigurnosnu i poslovnu validaciju.
