# Projekt 4 — Spiralni ciklus 82: utrka pri čišćenju objavljenog inbox targeta

## Test-first nalaz

Ciklus 81 nakon zamjene inbox roditelja provjerava inode targeta, a zatim poziva `Path.unlink()`. Između provjere identiteta i brisanja konkurentni zapisivač može zamijeniti target drugim sadržajem; brisanje po putanji tada može ukloniti tuđi target.

## Regresijski test

- Koristi stvarni privremeni direktorij, stvarni `os.link` i stvarnu datoteku.
- Simulira zamjenu inbox roditelja neposredno prije objavljivanja.
- U prozoru između provjere inode-a i `Path.unlink()` zamjenjuje target sadržajem konkurentnog zapisivača.
- Zahtijeva da import odbije objavljivanje, privremena datoteka bude očišćena i konkurentni sadržaj ostane netaknut.

## Verifikacija

Ovaj je commit namjerno test-first. Očekuje se da novi regresijski test reproducira mogući gubitak konkurentnog sadržaja na trenutnoj implementaciji ciklusa 81. Ne proglašavati ciklus uspješnim dok se ne zabilježi očekivani početni pad, zatim uvede izolirana korekcija i prođu svi exact-head CI poslovi.

## Granice

Samo istraživačka grana i Draft PR. Bez promjena na `main`, bez mergea, lokalne instalacije, aktivacije ili stabilnog runtimea. Test je sintetička filesystem regresija i ne dokazuje Lenovo runtime. Bez tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
