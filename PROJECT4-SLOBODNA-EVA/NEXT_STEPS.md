# Plan rada nakon registracije servera

## Faza A — provjera računa i troškova
- potvrditi Home Region, Free Tier status i točnu oznaku Always Free Eligible za svaki resurs;
- zabilježiti shape, OCPU/RAM, boot volume, javni IP i status;
- postaviti budžetska upozorenja/limite gdje ih OCI podržava;
- ne prelaziti na Pay As You Go niti stvarati plaćene resurse bez dogovora.
Ako A1 kapacitet nije dostupan, ne stvarati plaćenu instancu kao prečac.

## Faza B — pristup i hardening
- generirati Ed25519 SSH ključ na korisnikovu Windows računalu;
- Oracleu predati samo javni `.pub` ključ;
- spojiti se kao `ubuntu`;
- pokrenuti pripremljeni bootstrap iz Server Kit 0.2 nakon pregleda skripte;
- potvrditi arhitekturu `aarch64`, RAM, disk, firewall i korisnika `eva`;
- potvrditi da systemd runtime ostaje disabled dok aplikacija ne postoji i ne prođe testove.

## Faza C — minimalni runtime bez LLM-a
Implementirati i testirati:
- SQLite task ledger i event log;
- task states: queued/running/blocked/completed/failed;
- lease/heartbeat i idempotency key;
- checkpoint, retry s backoffom, timeout i stop flag;
- jednostavan scheduler koji bira jedan zadatak;
- audit log i health endpoint dostupan samo lokalno.

## Faza D — model i retrieval
- napraviti provider adapter i test stub;
- benchmarkirati 1–2 mala modela samo ako resursi dopuštaju;
- testirati hrvatski, reasoning, tool-call, memorijski retrieval i RAM;
- dodati dokumentni retrieval s izvorima;
- ne uvoditi Mem0/Letta prije usporednog testa s SQLite/RAG.

## Faza E — ograničeni alati i programerski sandbox
- MCP read-only alat za početak;
- izolirani container za kod;
- dozvoliti samo workspace read/write;
- zahtijevati review/test prije mergea ili deploymenta.

## Faza F — migracija povijesti
- prvo napraviti inventar svih EVA memorija, GitHub dokumenata, lokalnih arhiva, skripti, logova i izvještaja;
- svaku stavku označiti datumom, projektom, izvorom, SHA256 i statusom (uspjeh/neuspjeh/neprovjereno);
- uvoziti kopije u P4, ne premještati niti brisati original;
- Projekt 3 rekonstruirati iz stvarnih izvora, ne izmišljati.

## Prvi cilj
Dokazati jednu cjelovitu petlju:
`schedule -> task -> checkpoint -> process restart -> resume -> verify -> persist report -> schedule next task`
Bez dokazivanja ove petlje ne tvrditi da je samoaktivacija riješena.
