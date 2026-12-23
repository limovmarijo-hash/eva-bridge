# Projekt 3 — EVA Cloud Autonomy
## Arhitektura i sigurnosna pravila v0.2
Datum: 2026-12-23
Status: queue-driven prototip; nije deployan.

## Cilj i kriterij uspjeha
Izgraditi internetski agentni ciklus Eve koji ne koristi Marijevo Windows računalo, ne zahtijeva plaćanje i sam se ponovno aktivira odmah nakon uspješno završenog ciklusa. Glavni mehanizam nije raspored po satu: svaki uspješan ciklus mora predati sljedeći ciklus redu poruka, a Cloudflare Queue automatski aktivira Worker potrošač. Prva prihvatna točka: najmanje 10 uzastopnih stvarnih cloud ciklusa s provjerljivim ID-em, vremenom, ulaznim stanjem, zadatkom, rezultatom, troškom/kvotom i statusom.

## Neupitna ograničenja
1. Ciljani trošak: 0 EUR / 0 USD. Nema probnih pretplata, prepaid kredita, plaćenog plana, nadogradnje ni automatskog fallbacka na plaćeni servis.
2. Ako kvota ili ograničenje bude dosegnuto, ciklus se zaustavlja, bilježi razlog i ne pokušava kupiti dodatnu kvotu.
3. Ne koristiti Marijevo Windows računalo kao runtime, scheduler, proxy ili host.
4. Ne dirati postojeće Windows skripte i postojeći Task Scheduler.
5. API ključevi i tajne ne ulaze u Git, logove, promptove ni javne izvještaje.
6. Svaki ciklus je ograničen dnevnim budžetom, brojem tokena, duljinom prompta i dozvoljenim radnjama.
7. Nema live kripto naloga, plaćenih API-ja, javnog objavljivanja ili nepovratnih vanjskih radnji.

## Arhitektura v0.2 — događajno samonastavljanje ciklusa
- **Cloudflare Worker** je izvršno okruženje i jedini AI agentni runtime.
- **Cloudflare Queues** je primarni okidač. Jedna poruka pokrene jedan ciklus; nakon uspjeha Worker šalje sljedeću poruku. Queue automatski poziva consumer Worker. Ne postoji fiksni interval između uspješnog ciklusa i sljedećeg; novi ciklus se pokreće čim ga Queue isporuči.
- Isti Worker je producer i consumer. Consumer je konfiguriran s batch size 1 i max_concurrency 1 kako se ciklusi ne bi paralelizirali. Poruke koje ne uspiju nakon pet pokušaja šalju se u zaseban dead-letter Queue radi dijagnostike.
- **D1** čuva runtime_state, chain_state, zadatke, cikluse, memoriju i događaje. Jedinstveni trigger_key odbacuje ponovljenu isporuku poruke bez ponavljanja AI poziva.
- Ako se objava sljedeće poruke ne uspije, Queue poruka se retrya. Ponovljena isporuka ponovno provjerava postojeći ciklus i nastavlja bez ponavljanja inferencea.
- **Start/pause** endpointi zaštićeni su tajnim bearer tokenom. Start se poziva jednom za početak lanca; pause prekida slanje sljedeće poruke. Tajna se unosi kao Cloudflare Worker secret, nikad u Git ili razgovor.
- **Cron nije glavni scheduler.** Jedini Cron je dnevni recovery u 00:05 UTC, koji može poslati novu poruku ako je lanac još RUNNING, runtime READY i interni dnevni limit prethodnog dana bio dosegnut. Nema šest-satnog aktiviranja.
- **GitHub** služi za source/versioning/CI; nije runtime ni glavni scheduler.

## Besplatne kvote i realno ograničenje kontinuiteta
### Workers Free
- 100.000 Worker zahtjeva dnevno; 10 ms CPU po HTTP/Cron pozivu; queue consumer ima zasebno ograničenje trajanja.
- Dnevne kvote resetiraju se prema Cloudflare pravilima; račun mora ostati na Workers Free.

### Cloudflare Queues Free
- 10.000 operacija dnevno ukupno za slanje, čitanje i brisanje poruka.
- Maksimalno zadržavanje poruka na Free planu: 24 sata.
- Jedan ciklus koristi približno tri queue operacije (write/read/delete); 100 ciklusa dnevno je približno 300 operacija, daleko ispod kvote. Stvarna potrošnja mora se pratiti u dashboardu.
- Queue osigurava isporuku nakon potvrđenog zapisa, ali isporuka je barem-jednom, ne točno-jednom; zato D1 idempotentnost ostaje obvezna.
- Cloudflare Queues po zadanim postavkama skalira consumer paralelno; zato je eksplicitni `max_concurrency=1` nužan za jedan logički EVA ciklus odjednom.

### Workers AI Free
- 10.000 Neurons dnevno bez naknade; nakon dosezanja Free kvote zahtjevi na Free planu ne prolaze. Ne smije se prebaciti na Paid.
- Početni model kandidat: `@cf/zai-org/glm-4.7-flash`.
- Objavljena cijena modela u neurons: približno 5.500 Neurons / milijun ulaznih tokena i 36.400 / milijun izlaznih tokena. S promptom ograničenim na najviše 20 zadataka i osam memorijskih zapisa te odgovorom do 350 tokena, 100 kratkih ciklusa dnevno trebalo bi ostaviti značajnu rezervu prema 10.000 Neurons, ali to je procjena, ne garancija. Stvarni neuron usage mora se izmjeriti na Free računu prije povećanja.
- Interni limit je promijenjen s 4 na najviše 100 pokušaja dnevno. To nije raspored: uspješni ciklusi se nastavljaju odmah jedan za drugim dok ne nastupi dnevni limit, kvota, greška ili ručna pauza.
- Strogi limit od 100 je početna zaštita, a ne obećanje neprekidnog 24-satnog rada. Ako se besplatna AI kvota potroši ranije, sustav mora stati do dnevnog reseta. Besplatan neograničen AI inference nije potvrđen.

### D1 Free
- 5 milijuna redaka pročitanih dnevno, 100.000 zapisa dnevno i 5 GB ukupne pohrane.
- Kvote i greške moraju se bilježiti; nema fallbacka na plaćenu bazu.

## Fail-closed zaštita
1. Cloudflare račun mora biti potvrđeno Workers Free. Ne uključivati Workers Paid, prepaid AI credits ili plaćene dodatke.
2. Ne dodavati način plaćanja za projekt.
3. Autonomija je zadano isključena (`AUTONOMY_ENABLED=false`).
4. Runtime mora biti READY, a chain_state RUNNING prije obrade.
5. Interni dnevni limit najviše 100 pokušaja modela; svaki pokušaj se broji prije AI poziva.
6. Provider quota/billing/paid-plan greška postavlja trajni QUOTA_STOP. Dnevni recovery ne uklanja taj stop.
7. Nevaljan modelni izlaz, D1 pogreška ili nedostupan queue prekida nastavak; poruka se retrya samo gdje je sigurno.
8. Start endpoint odbija neautorizirane pozive i ne stvara drugi lanac dok je jedan već RUNNING.
9. Pause endpoint zaustavlja lanac prije sljedećeg ciklusa.
10. Odsutnost payment method nije sama po sebi dokaz da nema troška; prije deploya provjeriti stvarni plan, model entitlement i billing postavke.

## Ograničenja sposobnosti v0.2
- Model bira jedan od postojećih zadataka, analizira zadani tekst i sprema sažetak/memoriju.
- Kada ostane točno jedan aktivni zadatak i model ga označi dovršenim, smije predložiti jedan novi, strogo ograničen Project 3 follow-up zadatak. Worker validira naslov, opis, prioritet i uvjet dovršenosti prije upisa u D1.
- Novi zadatak mora biti offline analiza, arhitektura, planiranje testova ili dokumentacija; nema preglednika, shell naredbi, vanjskih API-ja, računa, tajni ni vanjskih radnji.
- Ako model ne predloži valjan sljedeći zadatak, lanac se zaustavlja. To je samostalno planiranje sljedećeg koraka, a ne još izvršavanje proizvoljnog koda ili GitHub izmjena.

## Faze
### Faza 0 — lokalni prototip
- Implementirati Queue producer/consumer, start/pause, dnevni recovery, idempotentnost i testove.
- Simulirati 10+ uzastopnih ciklusa, retry nakon greške slanja, quota stop i pause.
- Provjeriti da nema paralelnih lanaca ili duplih AI poziva.

### Faza 1 — Cloudflare račun
Potrebna je korisnikova pomoć samo za prijavu/otvaranje računa i provjeru Workers Free. Tajne korisnik unosi izravno u Cloudflare dashboard.

### Faza 2 — kontrolirani cloud test
- Kreirati jedan Queue, jedan D1 i jedan Worker tek nakon potvrde Free plana.
- Postaviti Worker secret, ostaviti autonomiju off, provjeriti health, zatim ručno uključiti i poslati prvi start.
- Prvih 10 stvarnih ciklusa uz pregled queue operacija i AI neurons.
- Ako postoji ikakva mogućnost naplate, isključiti automatizaciju i vratiti se na simulator.

### Faza 3 — kontinuirani rad
- Uključiti samonastavljanje sljedećih zadataka unutar odobrenih projekata.
- Tek nakon dokaza o sigurnom radu dodavati read-only vanjske alate. Nema autonomnog deploya ili write radnji.

## Otvorene prepreke
- Nije provjereno postoji li Cloudflare račun i na kojem je planu.
- Nije provjeren stvarni model entitlement i AI neurons potrošnja na računu.
- Queue, D1 i Worker nisu kreirani ni deployani.
- Nema stvarnih cloud ciklusa.
- v0.2/v0.3 sada dopušta ograničeno generiranje jednog follow-up zadatka kada ostane samo jedan aktivni zadatak. Nema općeg izvršavanja alata.

## Službeni izvori
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- GLM-4.7-Flash: https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/
- Queues pricing: https://developers.cloudflare.com/queues/platform/pricing/
- Queues Free announcement: https://developers.cloudflare.com/changelog/post/2026-02-04-queues-free-plan/
- Queue JavaScript APIs: https://developers.cloudflare.com/queues/configuration/javascript-apis/
- Queue configuration: https://developers.cloudflare.com/queues/configuration/configure-queues/
- Queue delivery semantics: https://developers.cloudflare.com/queues/reference/how-queues-works/
- D1 pricing: https://developers.cloudflare.com/d1/platform/pricing/

## Dnevnik
- 2026-12-23: v0.1 je pogrešno predložio Cron svakih šest sati kao glavni pokretač.
- 2026-12-23: v0.2 zamjenjuje ga event-driven Queue chaining; Cron ostaje samo dnevni recovery nakon internog limita.
