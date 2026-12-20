# Kalibrace odhadů

Poslední přepočet: 2026-12-19.

Zdroj: zapsané hodiny jednoho seniora v CRM (= Toggl) od 08/2026 do 19. 12. 2026, 145 ticketů,
528 h, a jeho 2 788 commitů ve 30 repozitářích. Commity se k ticketům přiřadily podle
repozitáře a dne záznamu času (kód ticketu v commitech není), u dnů s více tickety poměrem hodin.
Názvy zákazníků jsou vynechané: tenhle soubor se synchronizuje do všech projektů.

## Kategorie

| Kategorie | n | hodin celkem | ticket p50 | p80 | max | dní práce p50 / p80 | h/den práce p50 / p80 | kalendář p50 / p80 |
|---|---|---|---|---|---|---|---|---|
| Nový systém / integrace | 10 | 151,6 | 7,7 | 16,7 | 66,8 | 3 / 6 | 2,08 / 2,91 | 27 / 51 dní |
| Rozšíření | 36 | 76,2 | 1,6 | 2,3 | 13,2 | 1 / 2 | 1,09 / 1,80 | 1 / 9 dní |
| Oprava | 11 | 25,2 | 2,0 | 3,0 | 4,5 | 1 / 2 | 1,49 / 2,00 | 1 / 6 dní |
| Infrastruktura | 12 | 40,9 | 1,7 | 6,6 | 9,6 | 1,5 / 2 | 1,33 / 2,29 | 1,5 / 15 dní |
| Analýza / review | 9 | 17,2 | 1,6 | 2,6 | 4,0 | 1 / 2 | 0,98 / 1,22 | 1 / 12 dní |
| Nasazení / on-site | 15 | 64,7 | 2,4 | 6,7 | 16,8 | 2 / 3 | 1,11 / 2,45 | 8 / 21 dní |
| Provoz / diagnostika | 41 | 87,5 | 1,0 | 1,6 | 20,6 | 1 / 2 | 0,79 / 1,03 | 1 / 4 dny |
| Režie (porady, školení) | 11 | 64,5 | — | — | — | — | — | neodhaduje se |

Rozpad podle vlivů (vývojové kategorie):

| | n | p50 | p80 | max |
|---|---|---|---|---|
| Rozšíření, 1 repozitář | 24 | 1,6 | 2,0 | 6,2 |
| Rozšíření, 2+ repozitáře | 12 | 1,8 | 3,1 | 13,2 |
| Oprava bez HW | 7 | 1,8 | 2,9 | 3,0 |
| Oprava s HW (driver, terminál, tiskárna) | 4 | 3,2 | 4,5 | 4,5 |
| Nový systém bez HW | 6 | 12,9 | 22,2 | 66,8 |
| Nový systém s HW | 4 | 6,1 | 6,4 | 9,9 |

Nové systémy s HW vycházejí levněji jen proto, že ověření na místě se zapisovalo zvlášť do
tiketů Nasazení. Při odhadu celé dodávky obojí sečti.

## Co vysvětluje hodiny (vývojové tickety, n = 52 s commity)

| Veličina | Spearman ρ s hodinami |
|---|---|
| dny, kdy se na ticketu pracovalo | **0,72** |
| přidané řádky kódu | 0,58 |
| počet commitů | 0,47 |

Řádky kódu za hodinu seniora: medián 477, p20 172, p80 1 089. Velikost kódu proto slouží jen
ke kontrole, ne k výpočtu.

## Přesnost odhadů dopředu

Jen 5 ticketů mělo odhad zadaný před začátkem práce a lišící se od výsledku. Ostatní odhady
v CRM se doplňovaly zpětně podle zapsaného času, takže o přesnosti nic neříkají.

| Úloha | Kdo odhadoval | Odhad | Skutečnost |
|---|---|---|---|
| Rozšíření s HW (notifikace senzoru na výplatním automatu) | senior | 6 h | 3,6 h |
| Rozšíření (detekce platby bez dat) | senior | 3 h | 2,0 h |
| Rozšíření přes FE + cloud BE, 3 repozitáře (validace plateb) | vedoucí | 4 h | 13,2 h (6 dní) |
| Nasazení (aktualizace aplikací u všech klientů) | vedoucí | 10 h | 7,4 h |
| Analýza (prvotní test klientského panelu) | vedoucí | 3,5 h | 0,2 h |

Vzor: malé úlohy se přeceňují, úlohy přes víc vrstev podceňují. Proto pravidlo +1 sezení za vrstvu.

## Referenční příklady

| Úloha | Kategorie | Hodiny | Dní práce | Kód (přiřazený) |
|---|---|---|---|---|
| Správce kiosků: identita, build FE na kiosku, dávkové aktualizace (~10 podfunkcí) | Nový systém | 66,8 | 23 | +28 300 |
| Slack bot: schvalování úkolů, zápis do CRM | Nový systém | 22,2 | 15 | +10 600 |
| Vzdálená správa: instalace agentem, připojení z webu a mobilu, API server | Nový systém | 16,7 | 6 | +18 600 |
| Zálohy a obnova nastavení, fronta příkazů, náhled obrazovky | Nový systém | 9,0 | 5 | +17 900 |
| Platební protokol převedený ze staré aplikace | Nový systém s HW | 6,4 | 3 | +6 500 |
| Elektronická evidence tržeb: podpis a odeslání v backendu | Nový systém | 5,0 | 1 | +4 700 |
| Validace plateb na FE i cloud BE (3 repozitáře) | Rozšíření | 13,2 | 6 | +4 900 |
| Zablokování průzkumníka a admin profilu na kiosku | Rozšíření | 6,2 | 5 | +1 200 |
| Check-out vložením karty přes 3 vrstvy | Rozšíření | 4,2 | 2 | +6 900 |
| Notifikace otevření dveří (senzor) | Rozšíření s HW | 3,6 | 2 | +1 700 |
| Archiv a dotisk dokladů v servisním menu | Rozšíření s HW | 2,4 | 2 | +3 100 |
| Bot nabízí zařazení úkolu do projektu | Rozšíření | 2,0 | 1 | +140 |
| Zdraví disků v monitoringu | Rozšíření | 1,0 | 1 | +3 400 |
| Klávesnice na obrazovce v prohlížeči kiosku | Rozšíření | 0,4 | 1 | +580 |
| Oprava driveru validátoru bankovek podle datasetu | Oprava s HW | 4,5 | 1 | +4 500 |
| Chyby z nočního hlášení kiosků (terminály, logování) | Oprava s HW | 4,5 | 3 | +2 600 |
| Výjimka při uzávěrce terminálu | Oprava s HW | 2,0 | 1 | +770 |
| Přejmenování textu ve frontendech | Oprava | 0,3 | 1 | +290 |
| Přesun GitLabu na nový server | Infrastruktura | 6,6 | 2 | — |
| CI/CD pro tři frontendy | Infrastruktura | 9,1 | 4 | — |
| Nasazení produkce z tagu v CI | Infrastruktura | 2,0 | 2 | — |
| Aktualizace automatů jednoho klienta na novou platformu | Nasazení | 16,8 | 6 | — |
| Test platby na automatu na místě | Nasazení | 7,0 | 1 | — |

## Přepočet kalibrace (jednou za čtvrtletí)

1. **Čas:** `list_time_entries` s `groupBy: "ticket"` za období — jedno volání vrátí součty za
   všechny tickety. Dny práce: tentýž dotaz s `groupBy: "day"` po ticketech jen u vývojových
   úloh, nebo stránkování záznamů po 100. **Nikdy `get_ticket` ve smyčce přes desítky ticketů**:
   CRM MCP hlídá nadměrné používání.
2. **Popisy:** `list_tickets` po 50 (název stačí pro kategorii); detail jen u pár nejasných.
3. **Kód:** `git log --all --no-merges --since=… --author=… --numstat` v každém repozitáři;
   vyřaď zámky, buildy, obrázky, vendor; rozliš kód, testy a dokumentaci.
4. Přiřaď commity k ticketům podle repozitáře a dne, spočítej tabulky výš a přepiš je
   i v `SKILL.md` (tabulka kategorií).
5. Doplň přesnost odhadů dopředu: jen tickety, kde odhad vznikl před prvním záznamem času
   a liší se od výsledku. Hlavní zdroj je deník `~/obsidian/dvomar/Odhady.md` (řádky se
   skutečností): odhady v něm vznikly prokazatelně předem a poslední sloupec říká, co minuly.
   Pole odhadu v CRM nese od 12/2026 horní hranici (p80), ne p50.
6. Po přepočtu tabulek vynuluj korekce: korekce se počítá jen z řádků deníku novějších než
   poslední přepočet (datum přepočtu napiš do hlavičky tohoto souboru).
