# Projekt 4 — Spiralni sustav napretka Eve, ciklus 307

Datum: 2026-12-31 (Europe/Zagreb)

## Cilj
Dokazati fail-closed ponašanje objave activation receipt-a kada osvježavanje udaljene grane ne uspije.

## Spiralni regresijski scenarij
Relay repozitorij ima unaprijed dohvaćenu udaljenu granu te istodobno staged, unstaged i untracked lokalni rad. Osvježavanje remote-tracking refa namjerno se simulira kao neuspješno. Consumer mora prekinuti prije lookup-a, stvaranja receipt datoteke, staginga, commita, stashanja ili pushanja.

## Prihvatni kriteriji
- prvi i jedini Git korak je fetch točno konfigurirane udaljene grane;
- greška fetcha se propagira i nema nastavka u receipt workflow;
- HEAD, index, worktree, untracked datoteka, stash lista i postojeći remote-tracking ref ostaju nepromijenjeni;
- lokalni receipt ne nastaje.

## Granice
Test koristi privremeni lokalni i bare Git repozitorij te sintetičke podatke. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, promjene stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti. Nema mergea na main. Draft PR je naslagan na Spiral ciklus 306.
