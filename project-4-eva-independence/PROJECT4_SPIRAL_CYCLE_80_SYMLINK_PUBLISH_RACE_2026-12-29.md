# Projekt 4 — Spiralni ciklus 80: symlink race pri atomskom inbox publishu

## Cilj
Nastaviti ciklus 79 provjerom konkurentnog stvaranja simboličke poveznice na inbox target putanji neposredno prije atomskog `os.link` objavljivanja GPT odgovora.

## Regresijski test
- Koristi stvarni privremeni file, stvarni `os.symlink` i stvarni `os.link`; mockira samo Git relay čitanje.
- Konkurentni zapisivač stvara symlink koji pokazuje na datoteku izvan inboxa.
- Očekuje fail-closed rezultat: import vraća 0, symlink ostaje netaknut, vanjska datoteka zadržava izvorni sadržaj i privremena datoteka se uklanja.
- Test koristi zajedničke postojeće fixture pomoćne metode bez dupliciranja receipt/relay implementacije.

## Granice
Samo regresijski test i evidencija ciklusa; nema produkcijskih Bridge izmjena, instalera, konfiguracije, lokalnog runtimea, novih ovisnosti ili plaćenih servisa. Test u CI-ju provjerava sintetički filesystem na Linuxu i Windowsu; ne dokazuje Lenovo runtime ni desetominutnu aktivaciju. Projekt 4 ostaje odvojen i neovisan runtime.

## Verifikacija
Exact-head CI pending. PR ostaje Draft i temelji se na ciklusu 79; nema promjena na `main`, nema mergea.
