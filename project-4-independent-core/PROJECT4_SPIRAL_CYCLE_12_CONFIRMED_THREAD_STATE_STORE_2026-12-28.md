# Projekt 4 — Spiralni sustav napretka Eve, ciklus 12

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project4-thread-state-store-2026-12-28`  
Draft PR #46: `research/project4-existing-thread-reactivation-2026-12-28` → ova izolirana grana  
Opseg: implementacija i CI provjera lokalnog spremišta potvrđenog identiteta razgovora.

## 1. Polazni nalaz iz ciklusa 11

Ciklus 11 utvrdio je da Bridge akcija može provjeriti `expected_thread_id`, ali da u pregledanom lancu nije postojao neovisan i trajan izvor tog ID-a. Nije bilo opravdano instalirati prototip niti mijenjati stabilnu desetominutnu aktivaciju.

## 2. Izolirana implementacija

Dodano:
- `project-4-eva-independence/thread_identity_state.py`;
- `project-4-eva-independence/tests/test_thread_identity_state.py`.

Spremište:
- prihvaća samo verziju sheme 1 i thread ID strogo ograničenog formata;
- zahtijeva receipt sa statusom `response_received`, valjanim event ID-em, UUID correlation ID-em, UTC vremenom, tekstom odgovora i podudarnim SHA-256;
- zahtijeva da receipt sadrži isti thread ID koji se sprema;
- odbija pending/failed, pogrešan hash, drugi thread ID, nevaljane i zastarjele potvrde;
- odbija stanje starije od sedam dana i buduće vrijeme izvan dopuštenog odstupanja;
- koristi atomarno zapisivanje privremene datoteke i zamjenu ciljne datoteke;
- odbija symlink ciljne datoteke, prevelik zapis i dodatna/nepoznata polja pri učitavanju;
- ne sprema tekst odgovora ni aktivni URL u trajno stanje.

Modul je samostalan i nije povezan sa stabilnim launcherom, rasporedom, Bridgeom ili Consumerom.

Važno ograničenje: modul provjerava strukturu, vremensku svježinu, podudaranje thread ID-a i SHA-256 odgovora, ali ne kriptografski autentificira izdavatelja receipt-a niti potpisuje lokalno stanje. Na Windowsu se ACL nasljeđuje iz roditeljske mape; posebna ACL politika nije postavljena. Zato ovo još nije samostalna sigurnosna granica i ne smije se koristiti dok producer i povjerenje u lokalni zapis ne budu zasebno dokazani.

## 3. Neovisna CI provjera

Draft PR #46, CI run `52232485276`, točan head `a7589087342b8a258588090c6271cbf67b0d9852`:
- Python 3.10: 227/227 testova PASS;
- Python 3.11: 227/227 testova PASS;
- Python 3.12: 227/227 testova PASS;
- Python 3.13: 227/227 testova PASS;
- Python 3.14: 227/227 testova PASS;
- PowerShell 7 i Windows PowerShell 5.1 sintaksa: PASS.

CI potvrđuje testove i sintaksu repozitorija. Ne potvrđuje Windows UI Automation na Lenovo računalu.

## 4. Sigurnosne granice i preostali posao

- Receipt producer još nije nadograđen da nakon potvrđenog odgovora pribavi thread ID i upiše ga u receipt.
- Zato je ovo spremište dokazivo testirana pripremna komponenta, a ne dovršena integracija kontinuiteta razgovora.
- Nije dokazano da se thread ID može neovisno pročitati iz stvarnog Lenovo Chrome UIA toka.
- Nije izvršena instalacija, lokalna UIA akcija, promjena Task Schedulera, stabilnog Bridgea/Consumera, SQLite baze, Ollama modela ili Chrome prozora.
- PR #46 ostaje Draft i nespojen; baza PR-a je istraživačka grana ciklusa 11, ne `main`.

## 5. Odluka sljedećeg ciklusa

Sljedeći najmanje rizičan korak jest definirati i testirati producer koji u potvrđeni receipt veže thread ID iz izvora neovisnog o provjeri `expected_thread_id`. To se mora raditi samo u stagingu i bez izmjene stabilne desetominutne aktivacije. Dok takav receipt ne postoji, spremište se ne integrira u produkcijski tok.

**Zaključak ciklusa 12:** lokalno spremište identiteta razgovora i testovi uspješno su dodani u izoliranu granu, a puni Project 4 CI prošao je na pet Python verzija i oba PowerShell parsera. Problem izvora thread ID-a ostaje otvoren; stabilna aktivacija ostala je netaknuta.


## 6. Dodatna regresijska provjera — monotoni kontinuitet stanja

Neovisnim pregledom funkcije spremanja uočeno je da je ranija verzija mogla prihvatiti valjan, ali vremenski stariji receipt i njime prepisati novije potvrđeno stanje. To bi moglo vratiti spremljeni identitet razgovora unatrag nakon zakašnjele ili ponovljene isporuke.

U izoliranoj grani dodana je zaštita za sekvencijalne zapise:
- stariji receipt ne može zamijeniti novije potvrđeno stanje;
- potpuno isti receipt/event može se ponoviti idempotentno;
- isti event ID s različitim sadržajem odbija se;
- dva različita događaja s jednakim vremenom potvrde odbijaju se kao dvosmislen sukob;
- noviji, zaseban i valjan receipt može zamijeniti starije stanje;
- isteklo stanje može se osvježiti novom valjanom potvrdom, ali neispravno ili nečitljivo postojeće stanje ne prepisuje se tiho.

Dodano je pet regresijskih testova. Točan testni head d892d4411b7e532c7535dde2127045aa593c738f prošao je GitHub Actions run 52235116994:
- Python 3.10: PASS;
- Python 3.11: PASS;
- Python 3.12: PASS;
- Python 3.13: PASS;
- Python 3.14: PASS;
- PowerShell 7 i Windows PowerShell 5.1 sintaksa: PASS.

Ukupno je prošlo 232/232 testova u svakoj Python verziji (ranije 227 + 5 novih). Ovo potvrđuje sekvencijalnu logiku u testnom okruženju. Ne rješava utrku dvaju istodobnih pisaca: pozivatelj mora osigurati serijalizaciju zapisa. Ne autentificira izdavatelja receipt-a, ne dokazuje neovisno podrijetlo thread ID-a i ne potvrđuje Lenovo UIA/staging integraciju.
