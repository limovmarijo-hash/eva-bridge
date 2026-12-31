# Projekt 4 — Spiralni ciklus 79: direktorij stvoren tijekom atomskog objavljivanja

## Neovisna provjera ciklusa 78
Ciklus 78 dodao je regresiju u kojoj konkurentni zapisivač stvara običnu datoteku nakon ranije provjere odsutnosti inbox targeta, neposredno prije `os.link`. Time se potvrđuje da atomsko create-if-absent objavljivanje ne prepisuje konkurentni sadržaj.

## Dodatna rubna regresija
Ovaj ciklus pokriva drugi tip konkurentne zamjene: direktorij se stvara na target putanji neposredno prije `os.link`.
- Simulacija koristi stvarni privremeni file i stvarni `os.link`; konkurentna radnja stvara direktorij na odredištu.
- Očekuje se sigurno odbijanje u `FileExistsError` putanji jer target nije regularna datoteka.
- Potvrđuje se da se direktorij ne prepisuje, import vraća nulu, a privremena datoteka se uklanja.
- Samo regresijski test i ova evidencija; bez produkcijskog koda, instalera ili konfiguracije.

## Granice
Sintetički filesystem i mock Git. Ne dokazuje Lenovo runtime, lokalni Bridge dispatch niti stvarnu desetominutnu ChatGPT aktivaciju. Nema promjena na `main`, nema mergea, stabilnog runtimea, lokalne instalacije, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.

Status: Draft only; exact-head CI pending.
