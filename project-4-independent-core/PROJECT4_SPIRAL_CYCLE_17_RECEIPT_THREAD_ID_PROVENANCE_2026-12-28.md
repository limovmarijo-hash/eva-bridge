# Projekt 4 — Spiralni sustav napretka Eve, ciklus 17

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project4-thread-id-receipt-provenance-2026-12-28`  
Polazni head: `5a701430abf999e1658eafd6f2ff9e2630c4ce04` (Draft PR #55, ciklus 16)  
Opseg: read-only audit producer → response receipt → trajno stanje identiteta razgovora. Bez instalacije i bez promjene stabilne aktivacije.

## 1. Polazno stanje

Ciklusi 12–16 izgradili su izolirano spremište potvrđenog identiteta razgovora i postupno ojačali provjere putanja:
- spremanje samo uz receipt sa statusom `response_received`;
- provjera event ID-a, correlation ID-a, vremena potvrde, teksta odgovora i SHA-256;
- monotoni sekvencijalni zapis;
- odbijanje symlink/junction roditelja, leksičkog `..` traversal-a i junction završne putanje;
- Windows regresije za roditeljsku i završnu junction putanju.

Ciklus 16, Draft PR #55, točan head `5a701430abf999e1658eafd6f2ff9e2630c4ce04`, GitHub Actions run `52265460602`: uspjeh svih šest poslova (Python 3.10–3.14 i Windows 2025/Python 3.12). Windows posao uključio je fokusirani testni modul i PowerShell 7/Windows PowerShell 5.1 provjere sintakse.

## 2. Novo utvrđeno stanje producer lanca

Ponovno su pregledane datoteke s grane `research/project4-existing-thread-reactivation-2026-12-28`:

- `Start-Eva-HandoffActivation.ps1`, blob `10c5719b6bf7180c0970bec9bc3d51aec4470b39`;
- `project-4-eva-independence/gpt_activation_consumer.py`, blob `3e491892686492b9451507411d43a0b145c6db97`;
- `project-4-eva-independence/thread_identity_state.py`, iz ciklusa 16.

Nalazi:

1. PowerShell aktivator čita tekst odgovora iz UI Automation stabla i stvara response envelope s poljima `schema_version`, `correlation_id`, `captured_at` i `response_text`. U pregledanom envelopeu nema `thread_id`.
2. GPT activation consumer nakon korelirane potvrde izračunava SHA-256 i objavljuje receipt s `event_id`, `correlation_id`, `status=response_received`, vremenom, hashom i tekstom odgovora. Ne dodaje `thread_id`.
3. Novo spremište `thread_identity_state.py` zahtijeva `thread_id` unutar receipt-a te ga provjerava prije spremanja. Stoga postojeći producer trenutno ne može proizvesti receipt koji zadovoljava taj ugovor.
4. Odvojena Bridge akcija `continue_existing_chatgpt_thread_and_send` zahtijeva unaprijed poznat `expected_thread_id`. Ona ne smije sama proglasiti trenutno očitani URL očekivanim ID-em jer bi se izgubila neovisnost provjere.
5. Ova provjera potvrđuje statičko stanje koda. Ne potvrđuje sadržaj instaliranih datoteka na Lenovo računalu niti stvarno ponašanje Chrome UI Automation.

## 3. Zaključak ciklusa

Prepreka se pomaknula: postoji testirano spremište identiteta, ali lanac koji treba napuniti spremište još nema producer za thread ID.

Nije opravdano integrirati spremište niti uključiti akciju nastavka postojećeg razgovora dok se ne dokaže podrijetlo ID-a i njegovo vezivanje uz upravo potvrđeni odgovor.

## 4. Sljedeći najmanje rizičan korak

Na zasebnoj staging grani izraditi i testirati producer dopunu koja:

- nakon što je korelirani odgovor stvarno potvrđen, očita URL iz jedinstvenog Chrome UIA omniboxa pripadajućeg prozora;
- provjeri Chrome PID/HWND, HTTPS host i strogi `/c/<thread-id>` oblik;
- ponovno provjeri da se isti prozor i isti thread ID nisu promijenili između očitanja i potvrde;
- u response envelope veže thread ID uz postojeći correlation ID i odgovor;
- consumer validira sva polja i hash, pa tek tada izda receipt koji zadovoljava ugovor spremišta;
- spremište koristi prethodno potvrđeni ID za kasnije usporedbe, umjesto da ga u svakoj aktivaciji uči iz URL-a koji upravo provjerava.

Obvezne regresije: nedostajući/nevaljani ID, pogrešan correlation ID, promjena HWND/PID, promjena URL-a tijekom očitanja, home/new-chat ruta, pending/failed odgovor, pogrešan hash i pokušaj zamjene starijim receipt-om.

## 5. Zaštitne granice

- Ne mijenjati stabilnu desetominutnu aktivaciju, Task Scheduler, postojeći Bridge/Consumer, Chrome prozore, SQLite ili Ollama.
- Ne instalirati novi producer ni spremište na Lenovo računalo.
- Ne mijenjati `main`; nastaviti samo na izoliranim granama i Draft PR-ovima.
- Ne tretirati GitHub CI kao dokaz stvarnog Lenovo UIA ponašanja.
- Ne spajati response receipt s novim thread ID-om dok izvor i vremenska veza nisu testirani.
- Ne pohranjivati aktivni URL ni puni tekst odgovora u trajno stanje identiteta; spremište zadržava samo thread ID, vrijeme, event/correlation ID i hash.
- Ne uvoditi plaćene API-je ili usluge.

## 6. Dokazni status

| Tvrdnja | Status |
|---|---|
| Spremište identiteta i putanjske zaštite postoje u izoliranoj grani | Potvrđeno pregledom koda |
| Windows junction regresije ciklusa 16 | CI PASS na točnom headu |
| Aktivator envelope sadrži thread ID | Nije potvrđeno; pregledani envelope ga nema |
| Consumer receipt sadrži thread ID | Nije potvrđeno; pregledani receipt ga nema |
| Producer → spremište integracija | Nije implementirana |
| Stvarni Chrome UIA na Lenovo računalu | Nije provjeren |
| Instalacija na stabilni runtime | Nije izvršena |

**Odluka:** ciklus 17 utvrđuje sljedeću konkretnu prepreku i testni ugovor. Ne mijenja nijednu stabilnu funkcionalnost. Sljedeći ciklus treba raditi samo na produceru i njegovim dokazima, bez ponavljanja testova putanjskih zaštita koji su već prošli.
