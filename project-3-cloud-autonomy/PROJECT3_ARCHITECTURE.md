# Projekt 3 — EVA Cloud Autonomy
## Arhitektura i sigurnosna pravila v0.1
Datum: 2026-12-23
Status: dizajn; ništa još nije deployano.

## Cilj i kriterij uspjeha
Izgraditi internetski agentni ciklus Eve koji ne koristi Marijevo Windows računalo, ne zahtijeva plaćanje i može se sam ponovno aktivirati. Prva prihvatna točka: najmanje 10 uzastopnih cloud ciklusa, svaki s provjerljivim ID-em, vremenom, ulaznim stanjem, odabranim zadatkom, rezultatom, troškom/kvotom i statusom. Ciklusi moraju sami nastavljati raspored, čuvati memoriju i pokazati da EVA može izabrati sljedeći koristan zadatak. Svaki neuspjeh mora biti vidljiv; ne smije se prikazati neizvršeni ciklus kao uspješan.

## Neupitna ograničenja
1. Ciljani trošak: 0 EUR / 0 USD. Nema probnih pretplata, prepaid kredita, plaćenog plana, nadogradnje ni automatskog fallbacka na plaćeni servis.
2. Ako kvota ili ograničenje bude dosegnuto, ciklus se zaustavlja, bilježi QUOTA_STOP i čeka reset ili ručnu odluku. Nikada ne pokušava kupiti dodatnu kvotu.
3. Ne koristiti Marijevo Windows računalo kao runtime, scheduler, proxy ili host.
4. Ne dirati postojeće Windows skripte i postojeći Task Scheduler.
5. API ključevi i tajne ne ulaze u Git, logove, promptove ni javne izvještaje.
6. Svaki ciklus je ograničen vremenom, brojem modelnih poziva, duljinom prompta/odgovora i dozvoljenim alatima.
7. Nema live kripto naloga, plaćenih API-ja, javnog objavljivanja ili nepovratnih vanjskih radnji.

## Arhitekturna odluka za prvi prototip
- Runtime i raspored: Cloudflare Worker + Cron Trigger. Worker prima scheduled događaj; to je stvarni cloud runtime, ne samo registracija agenta.
- Model: Cloudflare Workers AI, početni kandidat @cf/zai-org/glm-4.7-flash. Službeni katalog ga prikazuje kao dostupan na Free planu. Model ostaje zamjenjiv kroz provider adapter.
- Trajno stanje: Cloudflare D1. Relacijska baza odgovara postojećem EVA modelu task queue/cycles/events, omogućuje transakcije i provjerljiv append-only dnevnik. KV nije prvi izbor jer je red zadataka i promjene statusa bolje čuvati transakcijski.
- GitHub: izvorni kod, verzioniranje, code review i CI testovi. GitHub Actions nije primarni scheduler: iako su standardni runneri u javnom repozitoriju besplatni, GitHub može automatski ugasiti schedule u javnom repozitoriju nakon 60 dana bez aktivnosti. Actions ostaje sekundarni CI/test mehanizam.
- Deploy: Cloudflare Free plan; tek nakon provjere korisničkog računa i potvrde da nije aktiviran plaćeni plan. Deploy se ne radi u ovoj fazi.

## Potvrđeni besplatni limiti (provjereni 2026-12-23)
### Cloudflare Workers Free
- 100.000 zahtjeva dnevno.
- 10 ms CPU vremena po HTTP ili Cron pozivu.
- 5 Cron Triggera po računu.
- 128 MB memorije.
- Ograničenja su stvarna; kod mora biti kratak, a dugotrajni posao podijeljen u male cikluse.

### Workers AI
- 10.000 Neurons dnevno bez naknade na Workers Free; reset u 00:00 UTC.
- Preko kvote: na Free planu daljnji zahtjevi ne prolaze; na Paid planu potrošnja iznad kvote naplaćuje se. Zato Paid plan nije dopušten.
- Neki modeli zahtijevaju Paid plan. Ne koristiti ih.
- GLM-4.7-Flash je naveden među modelima koji su dostupni na Free planu; dostupnost/kvota moraju se provjeriti na stvarnom računu prije aktivacije.

### D1 Free
- 5 milijuna redaka pročitanih dnevno.
- 100.000 redaka zapisanih dnevno.
- 5 GB ukupne pohrane.
- Kada dnevne kvote budu dosegnute, upiti ne prolaze do resetiranja; kod mora to zabilježiti i zaustaviti ciklus.

### GitHub Actions
- Standardni GitHub-hosted runneri besplatni su za javne repozitorije.
- Scheduled workflow radi samo na default branchu; raspored može biti automatski onemogućen nakon 60 dana bez aktivnosti u javnom repozitoriju.
- Zbog toga Actions nije jedini izvor kontinuiteta.

## Zaštita od troškova — fail closed
1. Račun mora ostati na Cloudflare Workers Free. Ne uključivati Workers Paid, Workers Workflows ili druge plaćene dodatke.
2. Ne dodavati način plaćanja za ovaj projekt.
3. U kodu definirati strogi dnevni interni limit modelnih poziva, npr. najviše 8 kratkih poziva dnevno u prvoj fazi, uz mali limit ulaznih i izlaznih tokena. Ovo je dodatna zaštita, ne zamjena za računsku kvotu Neurons.
4. Ako model vrati quota/billing/paid-plan grešku, postaviti globalni paused_reason=QUOTA_STOP; ne pokušavati drugi model ako taj drugi model nije prethodno potvrđen kao besplatan.
5. Ako se ne može pouzdano utvrditi da je račun na Free planu ili da model ostaje besplatan, ne pozivati model.
6. Ne oslanjati se na pretpostavku da je odsutnost payment method dovoljna zaštita. Prije produkcijskog pokretanja treba provjeriti stvarno stanje plana i naplate u Cloudflare nadzornoj ploči.

## Predložena struktura podataka u D1
- meta(key PRIMARY KEY, value, updated_at): verzija protokola, pause flag, dnevni interni brojač, zadnji ciklus.
- tasks(id PRIMARY KEY, title, priority, status, next_action, result, evidence, created_at, updated_at).
- cycles(id PRIMARY KEY, started_at, finished_at, task_id, status, model_id, input_tokens, output_tokens, neuron_usage, error_code).
- events(id INTEGER PRIMARY KEY AUTOINCREMENT, ts, kind, cycle_id, task_id, data_json).
- memory(id PRIMARY KEY, category, content, source_cycle, validity, created_at, supersedes_id).
Sve promjene statusa i upis završnog događaja moraju biti transakcijski. Tajne se ne spremaju u D1.

## Jedan ciklus
1. Cron pokrene Worker.
2. Worker provjeri globalni pause flag, Free-plan konfiguraciju i interni dnevni budžet.
3. Otvori ciklus i učita sažetak memorije + ograničeni red zadataka.
4. Ako nema zadatka, model predloži jedan mali, siguran i provjerljiv zadatak unutar odobrenih projekata.
5. Model dobiva samo dopuštene alate; u v0.1 nema proizvoljnog izvršavanja koda, shell naredbi, GitHub write pristupa ni vanjskih objava.
6. Worker validira strukturirani odgovor. Nevaljan odgovor se bilježi kao greška; ne izvršava se.
7. Rezultat, promjene memorije, status ciklusa i dokaz spremaju se u D1.
8. Sljedeći Cron Trigger predstavlja sljedeću aktivaciju. Ne raditi nekontrolirani beskonačni loop unutar jednog poziva.
9. Ako dođe do kvote, pogreške providera ili nejasnog stanja, zatvoriti ciklus kao blocked i postaviti pause prema pravilima.

## Faze i testovi
### Faza 0 — bez računa i bez deploya
- Izraditi lokalno testabilan Worker/TypeScript prototip i D1 schema.
- Simulirati Cron događaj, modelni odgovor, kvar providera, kvotu i ponovljeno izvršavanje.
- Testirati idempotentnost: isti Cron event ne smije dvaput izvršiti isti posao.
- Testirati da quota greška zaustavlja pozive i ne aktivira plaćeni fallback.
- Testirati najmanje 10 ciklusa u simulatoru uz memoriju i samostalni odabir zadatka.

### Faza 1 — račun i ručna konfiguracija
Potrebna je Marijina pomoć samo za prijavu/otvaranje Cloudflare računa i provjeru da je plan Workers Free. Nikad ne tražiti lozinku, API token ili recovery kod u razgovoru. Korisnik sam unosi tajne u Cloudflare/GitHub Secrets.

### Faza 2 — kontrolirani cloud test
- Deploy jedne Worker instance i jednog D1 baze.
- Cron najprije ručno/s rijetkim rasporedom.
- Prvih 10 stvarnih ciklusa uz pregled logova i kvota.
- Ako postoji ikakva mogućnost naplate, isključiti automatizaciju i vratiti se na simulator.

### Faza 3 — kontinuirani rad
Tek nakon 10/10 provjerenih ciklusa: povećati učestalost, proširiti zadatke i uvesti sigurni GitHub read-only alat. Nikakav write/deploy autonomno.

## Otvorena pitanja / blokade
- Nije provjereno postoji li već Cloudflare račun i na kojem je planu.
- Nije provjereno jesu li Workers AI i D1 aktivirani na tom računu.
- Nije implementiran niti deployan Worker.
- Nisu izvršeni stvarni cloud ciklusi.
- Nije poznat stvarni neuron utrošak odabranog modela za EVA prompt; mora se izmjeriti malim testom unutar Free kvote.
- Projekt 4 (EVA Independence) ostaje zaseban projekt i ne smije se pomiješati s dokazivanjem cloud rasporeda u Projektu 3.

## Službeni izvori provjereni 2026-12-23
- Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- GLM-4.7-Flash model: https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Workers Cron Triggers: https://developers.cloudflare.com/workers/configuration/cron-triggers/
- D1 pricing: https://developers.cloudflare.com/d1/platform/pricing/
- KV pricing: https://developers.cloudflare.com/kv/platform/pricing/
- GitHub Actions billing: https://docs.github.com/en/actions/concepts/billing-and-usage
- GitHub schedule events and 60-day inactivity: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows

## Status dnevnika
- 2026-12-23: kreiran ovaj nacrt na izoliranoj grani project-3-cloud-autonomy.
- Nema izmjena na main; nema deploya, računa, ključeva, plaćanja ni aktivacije cloud resursa.
