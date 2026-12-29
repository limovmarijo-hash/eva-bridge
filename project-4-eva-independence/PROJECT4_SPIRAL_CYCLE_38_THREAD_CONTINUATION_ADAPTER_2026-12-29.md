# Project 4 — Spiralni sustav napretka Eve, ciklus 38

Datum: 2026-12-29 (Europe/Zagreb)  
Polazna grana: `research/project4-thread-continuation-consumer-audit-2026-12-28`  
Polazni commit: `4afb8340cb65093cdff4e8d728733f3e91913e1c`  
Status: izolirani adapter i regresijski testovi; bez dispatcha, UI radnje ili lokalne instalacije.

## Nalaz iz ciklusa 37

PR #90 trajno sprema thread ID samo nakon što je potvrđeni odgovor konzumiran. PR #91 zatim je utvrdio da sljedeći `ActivationConsumer` ciklus još uvijek poziva novi-prozor launcher. Zato je spremljeni identitet još uvijek dokazno stanje, a ne aktivni odabir razgovora.

## Izolirani korak

Dodani su:
- `thread_continuation_adapter.py`: gradi strogo oblikovan Bridge schema-v2 desktop task iz `load_confirmed_thread_state`;
- `validate_existing_thread_result`: prihvaća samo rezultat s istim očekivanim i opaženim thread ID-em, potvrđenim Enter slanjem i istim foreground HWND-om prije i poslije radnje;
- `tests/test_thread_continuation_adapter.py`: regresije za valjan task, nedostajuće/zastarjelo stanje, osjetljiv tekst, nevaljani task ID, nepodudaran thread, promjenu foreground prozora i nepotvrđeni Enter;
- zaseban push trigger u Project 4 CI workflowu za ovu granu.

Očekivani thread ID čita se isključivo iz prethodno potvrđenog lokalnog stanja; ne izvodi se iz aktivnog Chrome URL-a.

## Granice

Ovaj ciklus **ne objavljuje task u relay**, ne poziva Bridge, ne šalje tipke i ne mijenja `ActivationConsumer`, launcher, scheduler ni stabilnu desetominutnu aktivaciju. Nema automatskog fallbacka u novi prozor jer adapter zasad samo izrađuje i provjerava payload.

To je namjerno ograničen korak: prije dispatcha mora se zasebno potvrditi siguran request-branch transport, rezultatni receipt i ponašanje kad Bridge/Chrome nisu dostupni. Lokalni Windows/Chrome UIA i stvarni isti-thread round-trip ostaju neprovjereni.

## Prihvatni kriteriji za ovaj ciklus

- Python 3.10–3.14 unit-test matrix prolazi.
- Windows Project 4 inbox/thread-state regressions i PowerShell syntax job prolaze.
- Task schema sadrži točno `action`, `text`, `expected_thread_id`.
- Nedostajuće ili zastarjelo stanje prekida izradu taska.
- Nevaljan rezultat, različit thread ili promijenjen HWND ne može biti označen uspješnim.

## Sigurnosne granice

Draft only; nema mergea u `main`, lokalne instalacije, promjene stabilnog runtimea, scheduler-a, Chrome prozora, SQLite/Ollama podataka, tajni, plaćenih usluga ni financijskih aktivnosti. Projekt 2 ostaje zaseban PAPER/historical projekt.
