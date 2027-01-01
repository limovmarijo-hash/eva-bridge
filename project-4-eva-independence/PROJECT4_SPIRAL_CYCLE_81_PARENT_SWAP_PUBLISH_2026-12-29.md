# Projekt 4 — Spiralni ciklus 81: zamjena inbox roditelja prije atomskog objavljivanja

## Test-first nalaz
Ciklusi 78–80 pokrili su konkurentno stvaranje finalnog inbox targeta. Ciklus 81 dodao je provjeru zamjene cijelog inbox direktorija neposredno prije atomskog `os.link` objavljivanja.

Prvi exact-head CI dokazao je problem: na Pythonu 3.11 i 3.12 test je pao jer je import vratio 1 umjesto 0, a status je prijavio `gpt_responses_loaded: 1`. Konkurentna zamjena direktorija i ponovno korištenje privremene putanje omogućili su objavljivanje pogrešnog sadržaja.

## Izolirana korekcija
- Privremena GPT response datoteka sada se stvara u roditeljskom direktoriju inboxa, a ne unutar zamjenjivog inbox direktorija.
- Bilježi se identitet inbox direktorija i privremene datoteke.
- Prije objavljivanja provjeravaju se identitet direktorija i identitet privremenog izvora.
- Nakon atomskog linkanja provjerava se identitet objavljenog inode-a i inbox direktorija.
- Ako je inbox zamijenjen, uklanja se samo target koji je dokazivo hardlink na privremenu datoteku koju je ovaj import stvorio.
- Test provjerava da zamjena inbox direktorija ne uzrokuje objavljivanje targeta ni curenje privremene datoteke.

## Verifikacija
Test-first neuspjeh zabilježen u runu 52433997159. Nova korekcija mora proći exact-head Python 3.10–3.14 i Windows/PowerShell CI prije potvrde. Staging installer blob pin osvježen je za promijenjeni Bridge izvor.

## Granice
Izolirana istraživačka grana i Draft PR. Bez promjena na `main`, bez mergea, lokalne instalacije, aktivacije ili stabilnog runtimea. CI filesystem testovi ne dokazuju Lenovo runtime ni race-free sandbox. Bez tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
