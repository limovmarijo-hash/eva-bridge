# Projekt 4 — Spiralni ciklus 81: zamjena inbox roditelja prije atomskog objavljivanja

## Hipoteza i test-first provjera
Ciklusi 78–80 provjerili su konkurentno stvaranje finalnog inbox targeta. Ovaj ciklus izolirano provjerava drugi dio iste granice: zamjenu cijelog inbox direktorija nakon stvaranja privremene datoteke, ali neposredno prije `os.link` objavljivanja.

Test modelira:
- stvarni privremeni direktorij i privremenu datoteku koju je Bridge stvorio;
- premještanje izvornog inbox direktorija i stvaranje novog direktorija na istoj putanji;
- konkurentno postavljanje datoteke na ponovno korištenoj putanji privremene datoteke;
- pokušaj atomskog objavljivanja kroz ponovno razriješenu putanju.

Očekivanje je fail-closed: import ne smije prijaviti odgovor kao uvezen, ne smije objaviti target u zamijenjenom direktoriju i mora očistiti privremenu datoteku iz izvornog direktorija.

## Granice
Test-only, naslagan na Spiralni ciklus 80. Ne mijenja produkcijski Bridge, installer, konfiguraciju, aktivaciju ni stabilni runtime. Sintetički filesystem; ne dokazuje Lenovo runtime. Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.

## Verifikacija
Test-first rezultat i exact-head CI moraju biti pregledani prije zaključka. PR ostaje Draft.
