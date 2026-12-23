# Početna arhitektura Slobodne Eve

## Načelo
Odvojiti identitet i podatke Eve od modela koji generira odgovore. Model je zamjenjiv servis; memorija, projektni zapisi, planovi, ovlasti i povijest izvršavanja pripadaju aplikaciji.

## Slojevi

1. **Identity & policy** — stabilne upute, ciljevi, granice, projektni registar i pravila odlučivanja.
2. **Memory** — događaji, epizode, činjenice, dokumenti, procedure i reference; izvori i datumi uz svaku tvrdnju.
3. **Task engine** — trajni red zadataka, prioriteti, rokovi, statusi, ponavljanje, deduplikacija i checkpoint.
4. **Orchestrator** — deterministički workflow s LLM koracima samo gdje je potrebno; prekid, nastavak, retry i ljudsko odobrenje.
5. **Model gateway** — adapteri za lokalne modele i vanjske providere; standardiziran ulaz/izlaz i budžeti.
6. **Tool gateway** — allowlist alata, najmanje ovlasti, vremenska ograničenja, audit log i odvojena autentikacija.
7. **Sandbox** — privremeni container/VM za generirani kod, testiranje i web preuzimanja; bez host socketova i tajni.
8. **Observability** — strukturirani logovi, metričke vrijednosti, health checks, tragovi alata i izvještaji.
9. **Interface** — web/chat sučelje i obavijesti; mobilni pristup kasnije.
10. **Supervisor** — systemd/worker proces, heartbeat, watchdog, restart i globalni prekidač.

## Predloženi tijek
`task created -> policy check -> planner -> approved workflow -> tool/model steps -> verification -> durable result -> memory update -> next task`

Ne smije postojati neograničena petlja. Svaki ciklus ima maksimalno vrijeme, broj koraka, resurse i dopuštene alate. Sljedeći zadatak se bira iz trajnog reda, a ne samo iz prompta.

## Pohrana
- SQLite u prototipu za transakcijske zapise, događaje, task queue i checkpoint metapodatke.
- Datoteke na disku za dokumente i veće artefakte; hash + izvor + licenca u manifestu.
- Kasnije PostgreSQL ako broj istodobnih radnika ili zahtjevi za udaljeni pristup to opravdaju.
- Vektorska/graph memorija tek nakon što retrieval benchmark pokaže da obična SQLite + full-text/RAG nije dovoljna.

## Kontinuitet vs. dugoročna memorija
Workflow checkpoint nije isto što i dugoročna memorija:
- checkpoint kaže gdje je zadatak stao i kako nastaviti;
- dugoročna memorija sadrži što je Eva naučila/zaključila kroz zadatke;
- izvorni dokumenti i sirovi zapisi ostaju referentni dokaz.
Potrebno je čuvati sve tri razine i ne stapati ih u jedan tekstualni prompt.

## Odvajanje projekata
P4 ima vlastiti kod i podatke. P1–P3 su naslijeđeni radni projekti i uvoze se kao arhivirani konteksti s provenijencijom. Ne mijenjati stare skripte prilikom migracije.
