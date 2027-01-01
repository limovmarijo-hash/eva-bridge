# Projekt 4 — Spiralni ciklus 84: provjera zamjene inbox leaf datoteke nakon objave

## Polazište
Ciklus 83 sigurno prekida import nakon zamjene inbox roditelja i više ne briše sadržaj kroz nepouzdanu putanju. Ovaj ciklus ispituje odvojeni slučaj: roditeljski inbox ostaje isti, ali konkurentni zapisivač zamijeni upravo objavljeni leaf nakon što je njegov inode provjeren, a prije nego što import poveća brojač.

## Test-first hipoteza
Ako se ciljna datoteka zamijeni nakon `os.stat(target)`, ali prije završne potvrde, metoda može vratiti `imported == 1` iako sadržaj na ciljnoj putanji više nije receipt koji je ova operacija objavila. Regresija zahtijeva da takva zamjena ne bude prijavljena kao uspješan import.

## Granice
Samo test i istraživačka grana naslonjena na ciklus 83. Nema izmjena Bridge produkcijskog koda, staging instalera, konfiguracije, lokalnog runtimea, stabilne desetominutne aktivacije ni `main`. Bez novih ovisnosti, tajni, plaćenih servisa ili financijskih aktivnosti.

## Verifikacija
Ovo je namjerno test-first ciklus. Očekivani rezultat je reproducibilan pad na Python/Windows CI-ju ako hipoteza vrijedi. Ne uvoditi korekciju dok pad nije potvrđen na točnom head SHA-u. CI ne dokazuje Lenovo runtime niti race-free filesystem sandbox.
