# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 36: ispravak potrošnje odgovora i trajno spremanje identiteta razgovora

Datum: 2026-12-28 (Europe/Zagreb)  
Radna grana: `research/project4-thread-state-cli-consumption-2026-12-28`  
Draft PR: #90, naslonjen na PR #88  
Točan code/test head: `dc460aa999c35ef96118844e7363b9e79dc7a04a`  
GitHub Actions run: `52337139650` — **SUCCESS, svih 6 poslova**

## 1. Zaštićena polazna točka

- PR #88 i njegov Windows junction regression ostaju Draft i nespojeni.
- Stabilna desetominutna aktivacija, Task Scheduler, Bridge/Consumer instalacije, Chrome prozori, lokalne baze i Ollama nisu mijenjani.
- `main` ostaje na `24fddee8897894127caff9e29293e08325443023`.
- Nije pokrenut lokalni installer, Bridge task, Windows UI Automation ni model inference.
- Nije korišten plaćeni servis ni vanjski model.

## 2. Dva stvarna nedostatka pronađena read-only revizijom

1. `autonomous_cli.py` prosljeđivao je cijeli potvrđeni receipt u `ModelObjectiveBacklog`, ali strogi ugovor selektora prihvaća samo `event_id` i `response_text`. To je moglo uzrokovati odbijanje valjanog odgovora prije nego što ga EVA upotrijebi.
2. Funkcija `persist_confirmed_thread_identity` već je postojala, ali CLI je nakon potrošnje odgovora samo arhivirao inbox datoteke. Nije pozivao spremanje potvrđenog `thread_id` u lokalno stanje.

## 3. Izolirani popravak

- CLI sada stvara minimalni dvo-poljski kontekst za model, a puni potvrđeni receipt zadržava odvojeno za provjeru podrijetla.
- Callback se poziva tek nakon što model uspješno vrati valjan odgovor selektora; tek tada se sprema potvrđeni identitet razgovora, pa se arhiviraju odgovarajuće inbox datoteke.
- Prije spremanja receipt se ponovno čita s diska i uspoređuje s točnim punim zapisom koji je prethodno učitan. Promijenjen, nestao ili nevaljan receipt odbija se i ostaje neobrađen.
- Adapter prihvaća eksplicitni skup putanja kako ne bi slučajno spremio ili arhivirao novije poruke koje nisu bile predane modelu u tom ciklusu.
- Dodana je zasebna opcija `--thread-identity-state`, zadano `~/.eva/project4-thread-identity.json`.

## 4. Neovisna provjera

GitHub Actions run `52337139650`, točan head `dc460aa999c35ef96118844e7363b9e79dc7a04a`:

- Python 3.10, 3.11, 3.12, 3.13 i 3.14: **PASS**.
- Python 3.10 pokrenuo je 266 testova: **OK**.
- Windows fokusirani inbox testni skup: 27 testova: **OK**.
- Windows junction testovi za inbox root, pretke i processed direktorij izvršeni su na Windows runneru i prošli.
- PowerShell 7 i Windows PowerShell 5.1 sintaktičke provjere: **PASS**.
- `py_compile`: **PASS**.

Prvi CI pokušaj na ranijem headu otkrio je pogrešnu Python line-continuation sintaksu u novom testu. Test je preuređen u parenthesized context managers, a novi točan head potom je prošao cijeli CI. Ne prikazuje se raniji neuspjeh kao uspješan rezultat.

## 5. Granice i otvoreni zahtjevi

- PR #90 ostaje Draft; nije spojen u `main`.
- Ovaj PR popravlja lokalnu obradu potvrđenih odgovora i trajno spremanje identiteta, ali **ne uključuje još taj spremljeni ID u stabilnu desetominutnu aktivaciju**.
- Odvojena Bridge akcija za nastavak postojećeg razgovora postoji kao izolirani prototip; stvarna Lenovo/UI Automation provjera i povezivanje s aktivatorom nisu potvrđeni.
- CI nije dokaz da je išta instalirano ili aktivno na korisnikovu Lenovo računalu.
- Ne mijenja se poznati stabilni mehanizam slanja, ne otvara se novi prozor i ne šalje se testna poruka.

## 6. Sljedeći najmanje rizičan korak

Na zasebnoj staging grani napraviti read-only pregled načina na koji se `project4-thread-identity.json` može učitati i proslijediti kao neovisni `expected_thread_id` u izoliranu akciju nastavka postojećeg razgovora. Prije bilo kakve lokalne aktivacije potrebno je testirati:
- nedostajući ili zastarjeli spremljeni ID;
- ID koji se ne podudara s aktivnim Chrome omnibox URL-om;
- promjenu HWND/PID ili URL-a između provjera;
- sprječavanje slanja i arhiviranja kada potvrda nije potpuna;
- očuvanje postojećeg desetominutnog rasporeda i poznatog dobrog slanja.

**Zaključak ciklusa 36:** otklonjena je pogreška u obliku odgovora i spojeno je trajno spremanje thread identiteta s točno onim odgovorima koje je EVA stvarno potrošila. Automatizirani testovi prolaze, ali kontinuitet istog razgovora na Lenovo računalu još nije dokazan niti je stabilna aktivacija promijenjena.
