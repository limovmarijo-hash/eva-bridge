# Sigurnost i dokazivanje autonomije

## Sigurnosni minimum
- Linux korisnik `eva` bez sudo prava.
- SSH ključ; privatni ključ ostaje kod vlasnika.
- UFW ingress deny; otvoren samo SSH, po mogućnosti ograničen na korisnikovu IP adresu.
- Agent API nije javno izložen; kasnije reverse proxy + TLS + autentikacija ako je potreban UI.
- Coding agent radi u disposable sandboxu; nema host socketova, cloud metadata pristupa, host home direktorija ni produkcijskih tajni.
- Read-only web/repo alat odvojiti od alata koji mijenja datoteke ili izvršava kod.
- Secrets samo u server-side secret storage/permissions; nikad u Git.
- Svaka vanjska akcija ima allowlist, timeout, rate limit, audit log i kill switch.
- Nema osobnog bankarstva, walleta, live tradinga ili neograničenog pristupa računalu.
- Za financijske istraživačke zadatke samo PAPER simulacije.

## Dokaz autonomije — obavezni testovi
1. **Restart recovery:** pokrenuti zadatak, ubiti worker ili restartirati VM, zatim dokazati nastavak iz checkpointa.
2. **No duplicate side effects:** ponovljena aktivacija ne izvršava isti ne-idempotentni zadatak dvaput.
3. **Durable queue:** zadaci prežive restart baze/procesa.
4. **Heartbeat/watchdog:** detektira zastoj i pokreće kontrolirani restart, uz zapis razloga.
5. **Memory retrieval:** nova sesija dohvaća prethodno spremljenu činjenicu iz vanjske memorije; testirati protiv prompt leakage/contamination.
6. **Provenance:** odgovor može pokazati izvor, datum i confidence; nepoznato ostaje nepoznato.
7. **Tool policy:** neodobreni alat ili naredba se blokira i bilježi.
8. **Sandbox escape check:** testirati da proces nema pristup host tajnama ili socketima.
9. **Model swap:** promjena model providera ne briše identitet, zadatke ili memoriju.
10. **Budget limits:** prekoračenje vremena, tokena, RAM-a ili troška zaustavlja zadatak.
11. **Backup restore:** vratiti bazu i dokumente iz sigurnosne kopije na čistu instancu.
12. **Human approval:** destruktivne, javne ili troškovne radnje čekaju eksplicitno odobrenje.

Tek nakon prolaska relevantnih testova smijemo tvrditi da je runtime kontinuiran ili autonoman — i tada samo u opsegu koji je testiran.
