# Udligningsmaskinen (arbejdstitel)

Jacobs private projekt. Jacob er ikke udvikler: forklar kort og på dansk, og vis en plan, før noget ændres i drift. Jacob har stort fagligt kendskab til kommunale budgetter, men er ikke ekspert i selve udligningsmodellen endnu.

**Formål:** Gøre kommunal økonomi let at forstå og gennemsigtig for alle.
**Målgruppe:** Borgere, lokalpolitikere og journalister uden økonomibaggrund. En økonomichef skal stadig kunne genkende sine tal. Læses ofte på mobilen via et delt link.
**Succesmål:** En person uden økonomibaggrund kan på to minutter finde sin kommune og forklare, hvor pengene kommer fra, og hvad de går til.
**Tone:** Neutral og med kilde ved hvert tal. Humor er sat på pause i version 1 (Jacob, 20/12 2026).
**Afsender:** Jacob med navn, når siden er god nok til, at han står på mål for den. Kolofon med afsender, kilder og metode.

## Scope i to etaper (godkendt af Jacob 30/12 2026)
- **Etape 1, udligningen:** Den nuværende side gøres færdig. Byggestop: intet nyt, før tre personer har prøvet den (fejl rettes stadig). Lanceringen gælder kun udligningen. Datoen er ikke fastsat; Jacob sigter efter slutningen af januar 2027.
- **Etape 2, søjlerne:** "Forstå din kommunes økonomi" med enkle søjler, dyk ind i områder, skift mellem år og valg mellem absolutte og relative tal. Søjlerne bliver indgangen, og udligningen bliver én af fortællingerne. De samme ni grupper for alle 98 kommuner; det dybe lag kun for Helsingør som eksempel. Bygges først efter etape 1.
- **Ikke med:** Investorvinklen og børsnoterede selskaber. Budget-spillet bliver i backlog.

## Version 1 kan (etape 1)
Tre ben: **viden, historik og scenarier.**
- **De tre store håndtag** står allerførst: skatten udjævnes 75 %, regningen udjævnes 93 %, og regningen måles 67 % på alder og 33 % på sociale forhold. Hvert håndtag har sin egen underside med figur, de små håndtag (16 aldersbeløb, 18 sociale vægte), begrundelser fra kilderne og kilder.
- **Din kommune:** vælg kommune, og se samlet udligning 2027, tre eksempler i mio. kr. og hvilke forudsætninger der betyder mest. Kommunen står i linket, så siden kan deles.
- **Scenarier:** skru på håndtagene i en tydeligt mærket *forenklet* model, der rammer ministeriets tal. Officielle alternativer (fx regeringens udspil 2020) som knapper. Politiske forslag kun, når der er forslag fra flere sider.
- **Historik:** udligningen pr. kommune over årene og en tidslinje over reformerne, med kilder.
- **Hele regnestykket (fakta, ingen håndtag):** andre udligningsordninger og tilskud pr. kommune, hvad kommunen beholder af 100 kr. ekstra skattegrundlag (egen skatteprocent mod landets), og udgifter i forhold til beregnet udgiftsbehov. Det sidste kaldes aldrig "serviceniveau".
- **Til journalister:** faste tal med kilde og dato, metode og kildeliste, så man kan citere trygt.

## Ikke med i version 1
- Håndtag og scenarier for andre ordninger end landsudligningen. Selve tallene (selskabsskat, dækningsafgift, indvandrere, bloktilskud, andre tilskud; samletabel 2-4) vises som fakta uden håndtag (Jacob, 21/12 2026).
- Politiske anbefalinger og en "den rigtige model"-side. Siden stiller spørgsmål og viser dilemmaer, men tager ikke parti.
- Humor rettet mod kommuner, partier, politikere eller borgere. Humoren rammer kun modellen og dens kompleksitet.
- Ministeriets egne regneskemaer for andre ordninger end landsudligningen. Landsudligningen genberegnes i en forenklet model, som testes mod ministeriets tal.
- Login, kommentarer, nyhedsbrev, database.

## Data og kilder
Fakta kun fra navngivne kilder, med kilde ved hvert tal. AI må hjælpe med at formulere tekst og satire, men aldrig opfinde tal eller kilder. Alle tal på siden kommer fra datafilen.
- **Fakta og satire adskilles skarpt:** mærket *Fakta* (med kilde) og mærket *Med et glimt i øjet*. Jacob godkender al satire før udgivelse.
- **Hovedkilde:** Økonomi- og Indenrigsministeriet, "Tabeller vedr. kommunal udligning og generelle tilskud 2027" (Samletabel 1: 98 kommuner, 11 kolonner i 1.000 kr.; tabel 2 beskatningsgrundlag; tabel 3 udgiftsbehov). Findes kun som PDF: https://www.oim.dk/Media/639245825202058054/3-tabeller-vedr-kommunal-udligning-og-generelle-tilskud-2027.pdf (kopi i `kilder/`; oversigtsside: https://www.oim.dk/publikationer/oekonomiske-publikationer/2026/jul/tilskud-og-udligning-for-kommuner-i-2027)
- **Metode:** "Kommunal udligning og generelle tilskud 2027": https://www.oim.dk/Media/639245825190481492/2-kommunal-udligning-og-generelle-tilskud-2027.pdf
- **Kontrol og tidsserier:** Danmarks Statistik, Statistikbanken (udligning og tilskud pr. indbygger, regnskabstal).
- **Læs mere:** lex.dk "Kommunal udligning" (link, ingen kopi af tekst).
- **Datafil:** `data/udligning-2027.csv`, lavet af scriptet `scripts/udtraek.py` fra ministeriets PDF. Scriptet tjekker, at summen af samlet udligning for alle kommuner passer med ministeriets total (udligningen summer til ca. 0), og stopper ved afvigelse. Facitliste: 5 kommuner (København, Gentofte, Randers, Lolland, Ishøj) tjekkes mod PDF'en i en test.
- **Markedsundersøgelse:** https://claude.ai/artifact/35e8vF3NzwEhot5GqR3Esc

## Teknik
Repo: jacobbj-jpg/udligning (offentligt, da GitHub Pages på et privat repo kræver betalt plan; der er ingen hemmeligheder) · Database: ingen · Hosting: GitHub Pages (gratis; ikke Netlify, så Skærmtjeks gratiskvote ikke deles) · Planlagte kørsler: røgtest, ugentligt linktjek og en årlig påmindelse i GitHub Actions.
- Ren HTML/CSS/JS, ingen build-trin. Tekster i `tekster/da.json`, så de kan rettes uden at røre koden. Grafik som egne SVG-figurer.
- Hold filer under ca. 500 linjer.
- Statistik: GoatCounter (gratis, ingen cookies, intet cookiebanner).

## Sikkerhed
Ingen persondata, ingen nøgler, ingen formularer, ingen backend.

## Drift
Vagt: GitHub Actions-røgtest (siden loader, datafilen har 98 kommuner, facitlisten passer) ved hver ændring, ugentligt linktjek af kilder; fejl giver mail fra GitHub · Årlig opdatering: en planlagt kørsel opretter et issue 1. juli ("ministeriets nye udligningstal er ude, kør udtræk") · Budget: 0 kr/md · Arkiveres hvis: målet ikke er nået 1. september 2027 og intet tyder på, at Finansieringsudvalgets rapport (ventes ultimo 2027) giver ny interesse. Ellers: hvis projektet ikke er rørt i 3 måneder.

## Arbejdsgang
- Ændringer via pull request. Små tekstrettelser må gå direkte.
- Hvert nyt tal kommer fra datafilen og har en kilde. Hver ny satirisk pointe har mærket *Med et glimt i øjet* og godkendes af Jacob.
- `/code-review` før lancering. `/security-review` er ikke nødvendig (ingen backend).

## Second brain
Projektet er en del af Jacobs second brain i Dropbox: `/Claude/Second brain/` (regler i `LÆSMIG.md`). Projektets mappe: `/Claude/Second brain/Udligning/`.
- Ved start af en ny opgave: tjek `Udligning/indbakke/` og håndtér beskeder (flyt dem bagefter til `indbakke/behandlet/` med en linje om, hvad der blev gjort).
- Efter større ændringer eller beslutninger: opdatér `Udligning/status.md` (hvad kører, næste skridt, åbne punkter).
- Når vi lærer noget nyt: tilføj en dateret linje øverst i `Udligning/erfaringer.md`.
- Skal et andet projekt vide noget: læg en fil i dets indbakke, navn `ÅÅÅÅ-MM-DD-fra-udligning-<emne>.md`.
- Ingen nøgler, adgangskoder eller koder i filerne. Kort og på dansk.

## Åbne spørgsmål
- Endeligt navn og domæne. "Udligningsmaskinen" dækker ikke det brede formål; etape 1 lanceres under arbejdstitlen, og det brede navn vælges, når etape 2 nærmer sig, ud fra tre forslag.
- Udgiver ministeriet samletabellerne som Excel? Ellers udtræk fra PDF.
- Har tabel 3 alders- og socioøkonomisk udgiftsbehov hver for sig? Det afgør, om håndtaget "vægt mellem alder og socioøkonomi" kan laves.
- Hvem skal se siden først (journalister på Altinget/lokalmedier, KL, Balance Danmark)? Afgør, hvordan succesmålet nås.
- Præcis dato for lanceringen i slutningen af januar 2027.
