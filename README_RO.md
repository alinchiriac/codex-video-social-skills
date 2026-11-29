# Video → 3 reel-uri → descrieri → Metricool

Acest repository conține două skill-uri pentru Codex:

- **video-editor**: alege trei idei complete din filmare, montează reel-uri verticale, adaugă subtitrări cu accent colorat pe cuvântul rostit și verifică exporturile.
- **metricool-publish**: pregătește descrierile pe rețele, ghidează conectarea propriului cont Metricool și programează/publică numai după aprobarea explicită a materialelor, textelor, destinațiilor și orei.

Titlurile din video și subtitrările urmează limba vorbirii, dacă utilizatorul nu cere traducere. Descrierile pentru rețele pot avea altă limbă. Exemplu: discurs, titlu și captions în engleză, descrieri Facebook/Instagram în română.

## Acces la repository-ul public

Repository: https://github.com/alinchiriac/codex-video-social-skills

Linkul poate fi citit fără invitație sau acces la contul proprietarului. Repository-ul poate fi găsit și de alte persoane; nu este „unlisted”. Conturile Metricool și rețelele sociale se conectează separat, de fiecare utilizator.

Dacă Codex nu poate citi direct linkul în mediul respectiv, se poate clona repository-ul sau descărca arhiva, apoi deschide folderul local în Codex:

```sh
git clone https://github.com/alinchiriac/codex-video-social-skills.git
cd codex-video-social-skills
```

Nu este necesară autentificarea GitHub pentru citirea/clonarea acestui repository public. Nu se cer parole sau token-uri în chat și nu se copiază autentificarea proprietarului.

## Mesaj de trimis împreună cu linkul

> Citește README.md, README_RO.md și START_HERE.md din acest repository. Ajută-mă să instalez cele două skill-uri pe calculatorul meu, să verific uneltele video și să îmi conectez propriul cont Metricool. Ghidează-mă pas cu pas, inclusiv în browser dacă ai această opțiune; autentificarea și acordarea accesului le fac eu. Nu încărca public, nu programa și nu publica materiale în timpul instalării. Dacă linkul nu este accesibil în mediul tău, ajută-mă să clonez sau să descarc repository-ul public și să deschid copia locală.

## Instalare

După clonare/descărcare, din folderul repository-ului:

```sh
python3 install.py
```

Pe Windows, comanda poate fi `python install.py`. Installerul pune ambele skill-uri în `$CODEX_HOME/skills` sau `~/.codex/skills` și nu suprascrie instalări diferite existente. Poate fi necesară o sesiune nouă de Codex pentru descoperirea lor. Se poate instala separat cu `--skill video-editor` sau `--skill metricool-publish`.

Montajul necesită Python 3.10+, FFmpeg/ffprobe, Pillow pentru subtitrări colorate și un font local. Transcrierea poate folosi faster-whisper sau whisper.cpp cu un model local. Codex trebuie să folosească același mediu Python în care au fost instalate pachetele.

Instrucțiunile complete și verificarea dependențelor sunt în [START_HERE.md](START_HERE.md) și [README.md](README.md).

## Conectare Metricool

Ghidul este în [setup.md](skills/metricool-publish/references/setup.md). Se folosește contul utilizatorului nou, prin conexiunea disponibilă în Codex sau prin serverul MCP oficial cu autentificare OAuth. O instalare Claude nu este necesară. Browserul poate fi operat asistat doar dacă mediul Codex oferă acele unelte; parolele, MFA și acordarea accesului rămân la utilizator.

Conectarea se verifică prin citirea brandurilor și rețelelor disponibile, fără postare de test. Utilizatorul își alege brandul, conturile, limba și fusul orar. Autentificarea nu reprezintă aprobarea unei postări.

## Utilizare

> Folosește $video-editor pentru a alege trei momente distincte din filmarea mea și a crea trei reel-uri verticale. Evidențiază cuvântul rostit în galben. Pregătește descrieri separate pentru Instagram și Facebook, în vocea brandului meu. Păstrează totul ca draft pentru revizuire.

> Folosește $metricool-publish pentru a pregăti pachetul exact de publicare pentru brandul și conturile alese de mine. Arată-mi clipurile finale, textele și programarea și așteaptă aprobarea mea explicită înainte de upload public sau publicare.

Trei reel-uri pe Facebook și Instagram înseamnă trei video-uri și șase drafturi de postare. În acest flux: maximum cinci hashtag-uri pe Instagram; Stories separate, la cel puțin un minut distanță pe aceeași rețea; statutul Scheduled nu înseamnă Published. O modificare a fișierelor, textelor, destinațiilor sau programării invalidează aprobarea anterioară.

QA se face pe fișierele finale. Verificările tehnice și transcrierea nu înlocuiesc ascultarea sau verificarea sincronului buze–voce. Ce nu a fost verificat rămâne explicit în raport.

## Ce este testat

Testele locale folosesc materiale sintetice și răspunsuri simulate, fără conturi reale, publicări sau chei. Conectarea și publicarea Metricool trebuie validate în mediul noului utilizator. Nicio filmare personală, descriere pentru un brand real, cheie, sesiune OAuth sau configurație de cont a autorului nu este inclusă în pachet.
