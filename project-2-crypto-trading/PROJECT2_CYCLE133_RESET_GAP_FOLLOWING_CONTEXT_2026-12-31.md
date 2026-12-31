# Projekt 2 — ciklus 133: reset snapshot unutar postojećeg gap konteksta

## Nalaz

Ciklus 132 zaključava slučaj u kojem reset snapshot samostalno ne smije proizvesti snapshot-gap brojače ni forenzički kontekst. Ostaje zasebna granica: reset snapshot može se pojaviti nakon stvarnog ne-reset snapshot jaza, unutar već otvorenog prozora sljedećih opaženih događaja.

## Izolirana provjera

Novi test umeće reset snapshot između delta događaja nakon jednog stvarnog ne-reset snapshot jaza. Provjerava da:
- ostaje točno jedan gap događaj i točan broj preskočenih ID-jeva;
- reset se evidentira zasebno;
- reset snapshot ostaje u sljedećem prozoru prethodno otvorenog konteksta kao stvarno opaženi događaj;
- reset ne stvara drugi gap kontekst;
- integritet ostaje REVIEW_REQUIRED zbog stvarnog jaza.

Test ne mijenja produkcijski replay kod, strategiju, pragove, naknade, slippage ili trgovačko ponašanje.

## Sigurnosne granice

PAPER/research test-only. Nema live tradinga, računa, naloga, sredstava, tajni, plaćenih servisa, novih ovisnosti ili lokalnih Lenovo/EVA promjena. Draft/nespojeno; naslagano na ciklus 132, ne na main. Exact-head Python 3.10–3.14 i Windows CI obvezni.


## Ciklus 134 — reset snapshot u prethodnom prozoru kasnijeg jaza

Dodana je izolirana regresija za simetričnu granicu prethodnog konteksta: reset snapshot nakon ranijeg jaza ostaje stvarni kronološki događaj u prethodnom prozoru sljedećeg ne-reset jaza. Test zahtijeva točan slijed prethodnih događaja, dva stvarna gap događaja, pet preskočenih ID-jeva, jedan zasebno evidentiran reset i status REVIEW_REQUIRED. Nema promjena produkcijskog replaya ni PAPER granica.


### Ciklus 134 — korekcija testnog CSV zaglavlja

Neovisna provjera izvornog sadržaja otkrila je da je novi testni CSV header sadržavao doslovni backslash-n umjesto newline znaka. Ispravljen je prije prihvaćanja ciklusa; produkcijski kod nije mijenjan. Exact-head CI ponovno se pokreće na ispravljenom commitu.
