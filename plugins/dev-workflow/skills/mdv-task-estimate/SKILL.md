---
name: mdv-task-estimate
description: Odhad času vývojové úlohy podle skutečných hodin z podobných dřívějších úloh — počet pracovních sezení × kalibrované hodiny na sezení, rozsah p50–p80. Výchozí je pár vět do chatu; `--crm <ticket>` zapíše odhad do ticketu, `--doc` vytvoří interní odhad + nabídku jako HTML. Každý odhad jde do deníku a porovnává se se skutečností, takže se další odhady zpřesňují.
user-invocable: true
disable-model-invocation: true
argument-hint: "[--crm <kód ticketu>] [--doc] [--rate 875] [--lang cs|en] [--dir docs/odhady] [--currency CZK] <popis úlohy>"
---

# Skill: odhad úlohy

Odhaduje **hodiny seniora**: zadání, rozhodnutí, kontrolu výstupu LLM, ověření na živém
systému nebo HW, nasazení a koordinaci. Kód, testy a dokumentaci píše LLM a ty se
neodhadují zvlášť. Metoda vychází z dat, ne z procent fází: viz `reference/kalibrace.md`
(145 ticketů, 528 h, 2 788 commitů, 08–12/2026).

**Co z dat plyne (a proč skill vypadá takhle):**
- Hodiny nejlépe vysvětluje **počet dní, kdy se na úloze pracovalo** (pořadová korelace 0,72),
  ne velikost kódu (0,58). Řádky za hodinu kolísají od 170 do 1 100 (p20–p80): LLM napíše
  2 000 řádků stejně rychle jako 200, senior ale každou podfunkci zadává, kontroluje a ověřuje.
- Proto se odhaduje **počet sezení** (pracovních bloků, které končí ověřeným výsledkem) a ten se
  násobí kalibrovanými hodinami na sezení podle druhu práce.
- Předchozí verze skillu (fáze v %, „nová integrace 1,5–7,5 h") podhodnocovala nové systémy
  zhruba 2× a přeceňovala malé úpravy. Ruční odhady dopředu: rozšíření s HW 6 h → skutečnost
  3,6 h; rozšíření přes FE + cloud BE 4 h → 13,2 h.

## Parametry

| Parametr | Výchozí | Popis |
|---|---|---|
| (žádný) | — | odhad v pár větách do chatu, nic se nezapisuje kromě deníku |
| `--crm <kód>` | vypnuto | navíc zapíše horní hranici odhadu do pole odhadu v ticketu (bez komentáře) |
| `--doc` | vypnuto | navíc vytvoří interní odhad a nabídku jako dva HTML |
| `--rate` | 875 | hodinová sazba (jen `--doc`) |
| `--lang` | cs | jazyk HTML (jen `--doc`) |
| `--dir` | docs/odhady | kam uložit HTML (jen `--doc`) |
| `--currency` | CZK | měna (jen `--doc`) |

Dvojice `--klíč hodnota` jsou přepínače, zbytek je popis úlohy. S `--crm` a bez popisu je
zadáním název a popis ticketu. Kód ticketu v popisu bez `--crm` se jen poznamená do deníku,
do CRM se nepíše.

## Postup

0. **Zpřesni kalibraci z deníku** (viz „Deník a zpřesňování"): doplň skutečné hodiny
   uzavřených odhadů a spočítej korekci pro kategorii.
1. **Prozkoumej kód.** Najdi dotčené moduly a 2–3 podobné hotové implementace (Glob/Grep/Read,
   u širšího rozsahu paralelní Explore agenti). Zjisti, kolik repozitářů a vrstev úloha mění
   a jestli jde výsledek ověřit simulátorem, nebo jen na živém zařízení.
2. **Urči kategorii** podle tabulky níže. Úloha, která nemění kód (diagnostika, nasazení,
   infrastruktura), má vlastní kategorii — neodhaduj ji jako vývoj.
3. **Spočítej sezení** podle pravidel níže a každé pojmenuj pár slovy (co je na konci ověřené).
4. **Hodiny:** `p50 = sezení × h/sezení p50 × korekce`, `p80 = sezení × h/sezení p80 × korekce`.
   Zaokrouhli na půlhodiny.
5. **Zkontroluj proti referenční třídě.** Leží-li p50 mimo rozsah „ticket p50 – max" kategorie,
   řekni proč (např. nový systém o 8 podfunkcích). Najdi v `reference/kalibrace.md` nejbližší
   příklad.
6. **Kalendář** = rozpětí kategorie (p50–p80), ne hodiny × násobek.
7. **Nejistota, která mění počet sezení o 2 a víc** (je potřeba HW? existuje už API?):
   neptej se předem, odhadni s rozumným předpokladem, řekni ho a řekni, kolik by vyšlo jinak.
   Odpověď uživatele odhad přepočítá (viz níže).
8. **Zapiš do deníku**, pak výstup podle režimu.

## Kategorie a kalibrace

h/sezení = zapsané hodiny ÷ dny, kdy se na ticketu pracovalo (medián přes tickety).
„Ticket" = celkové hodiny na ticket. Zdroj a rozptyl v `reference/kalibrace.md`.

| Kategorie | Kdy | h/sezení p50 | p80 | ticket p50 | p80 | max | kalendář p50–p80 |
|---|---|---|---|---|---|---|---|
| **Nový systém / integrace** | nový modul, protokol, zařízení, služba, cross-repo funkce | 2,1 | 2,9 | 7,7 | 16,7 | 66,8 | 4–7 týdnů |
| **Rozšíření** | nová funkce v existujícím modulu | 1,1 | 1,8 | 1,6 | 2,3 | 13,2 | 1–9 dní |
| **Oprava** | chyba v kódu, změna logiky | 1,5 | 2,0 | 2,0 | 3,0 | 4,5 | 1–6 dní |
| **Infrastruktura** | CI/CD, servery, deploy, přístupy | 1,3 | 2,3 | 1,7 | 6,6 | 9,6 | 2–15 dní |
| **Analýza / review** | rešerše, audit, code review, dokumentace | 1,0 | 1,2 | 1,6 | 2,6 | 4,0 | 1–12 dní |
| **Nasazení / on-site** | aktualizace u klientů, HW na místě, příprava kiosku | 1,1 | 2,5 | 2,4 | 6,7 | 16,8 | 1–3 týdny |
| **Provoz / diagnostika** | hlášení zákazníka, logy, zjistit proč | 0,8 | 1,0 | 1,0 | 1,6 | 20,6 | 1–4 dny |

Režijní čas (porady, školení, e-maily) se neodhaduje.

## Počítání sezení

Sezení je jeden pracovní blok seniora, který končí **ověřeným** výsledkem: commit, který prošel
kontrolou, nasazená verze, odpověď zákazníkovi. Počítej:

- **+1 za každou samostatně ověřitelnou podfunkci.** „Zobrazit stav tisku a resetovat frontu" jsou dvě.
  Velký nový systém rozepiš na podfunkce a počítej každou (správce kiosků: 23 sezení na ~10 podfunkcí).
- **+1 za každou další vrstvu nebo repozitář, kde se mění kontrakt** (FE ↔ BE ↔ cloud). Stejná
  změna ve dvou repozitářích bez změny rozhraní se nepočítá.
- **+1 za ověření na živém systému nebo HW**, které nejde nahradit simulátorem nebo mockem.
  Je-li nutná cesta na místo, patří do samostatné úlohy kategorie Nasazení.
- **+1 za nasazení na víc míst** (každá skupina klientů s jinou verzí nebo konfigurací).
- **+1 za nejasné zadání**, které vyžaduje odpověď zákazníka nebo kolegy (čekání se nepočítá,
  počítá se sezení navíc po odpovědi).
- Minimum 1 sezení.

U opravy, kde příčina není známá, je první sezení diagnostika. Odhaduj ji jako Provoz a opravu
zvlášť, až bude příčina jasná.

## Deník a zpřesňování

Deník je poznámka `~/obsidian/dvomar/Odhady.md` v Obsidian vaultu: synchronizuje se mezi
všemi stroji, kde se odhaduje, a uživatel ji čte i opravuje sám. `~/obsidian` je na každém
stroji odkaz na vault (nebo vault sám). Když chybí, odhad vrať a řekni, že se do deníku
nezapsal — jinam ho neukládej.

Jeden řádek tabulky na odhad, nové řádky na konec:

```
| 2026-12-20 | <kód nebo –> | <repozitář> | <úloha pár slovy> | rozšíření | 3: UI stavu tisku; reset fronty; ověření na tiskárně | 3,5 | 5,5 | | |
```

**Odpověď na odhad.** Když uživatel na odhad odpoví upřesněním („HW není potřeba", „API už
existuje", „ještě export do CSV"), přepočítej sezení, **přepiš tentýž řádek** (stejné datum a úloha)
a vrať nový odhad stejně krátce s tím, co se změnilo. Když řekne skutečnost („trvalo to 6 h"),
zapiš skutečnost a do posledního sloupce jednou větou, co odhad minul (chybějící sezení, jiná kategorie).

**Skutečnost z CRM** (krok 0, jen když má deník řádky s kódem ticketu bez skutečnosti a je dostupné CRM MCP):
jedno volání `list_tickets` s `closed: true`, `updatedFrom` = nejstarší otevřený odhad,
`limit: 50` (stránkuj přes `offset`), a spáruj podle kódu; `loggedHours` je skutečnost.
Ticket bez kódu v deníku se nedohledává.
**Nikdy `get_ticket` ve smyčce** — CRM MCP hlídá nadměrné používání.

**Korekce.** Pro kategorii vezmi posledních 10 řádků se skutečností, novějších než „Poslední přepočet“
v `reference/kalibrace.md`; je-li jich aspoň 3,
`korekce = medián(skutečnost ÷ p50)`, omezená na 0,5–2. Jinak 1. Korekce ≠ 1 se uvede ve
výstupu. Když korekce kategorie dlouhodobě vychází mimo 0,8–1,25, navrhni přepočet kalibrace
(`reference/kalibrace.md`).

## Výstup

### Výchozí (do chatu)

Tři až pět krátkých vět, bez tabulek a nadpisů:

> Rozšíření, 3 sezení (UI stavu tisku, reset fronty, ověření na tiskárně): **3,5 h, nejvýš 5,5 h**,
> kalendářně do týdne. Podobné bylo zrušení rezervace z kiosku — 2,5 h. Počítám s tím, že stačí
> simulátor tiskárny; když ne, přibude sezení a vyjde 4,5–7 h.

Korekci z deníku zmiň jen, když není 1 („o 20 % víc podle 4 posledních rozšíření").
Je-li odhad nad p80 kategorie, navrhni úlohu rozdělit.

### `--crm <kód>`

Zapíše odhad do ticketu hned — parametr je souhlas. Ptá se jen ve výjimkách níže.

1. **Ticket:** `list_tickets` se `search: <kód>` (jedno volání) → `id`, řešitel, `estimateHours`,
   `loggedHours`. Bez popisu úlohy načti zadání jedním `get_ticket`.
2. **Zapiš** `update_ticket` s `estimateHours` = **p80**. Odhad se po odchodu úkolu z backlogu
   zamkne a stává se závazkem: do p80 se vejdou 4 z 5 podobných úloh. Nic jiného neměň
   (termín, fázi, štítky, řešitele) a nepiš komentář.
3. **Výjimky — nezapisuj a zeptej se:**
   - ticket už odhad má → ukaž starý a nový;
   - ticket je přidělený někomu jinému → kalibrace platí jen pro autora (viz Platnost kalibrace);
   - odhad je zamčený → nabídni žádost o změnu odhadu (`create_ticket_request`, typ
     `estimate_change`), podej ji jen po potvrzení.
4. **Upozorni** (ale zapiš), když na ticketu už je zapsaný čas: odhad po začátku práce se
   do kalibrace nepočítá — v deníku to poznač v posledním sloupci.
5. Do chatu stejný krátký výstup + „do <kód> zapsáno <p80> h".
6. Když odpověď uživatele odhad změní a ticket ještě není zamčený, přepiš pole znovu
   (odhad zapsaný v tomtéž rozhovoru není „ticket už odhad má").

### `--doc` (dva HTML soubory)

Interní odhad a nabídka pro klienta, oba v adresáři `{dir}/{date}-{task}/` (malá písmena,
spojovníky), nikdy volně v `{dir}/`. Pozdější PDF nabídky jde do stejného adresáře.

| Soubor | Šablona | Pro koho | Obsah |
|---|---|---|---|
| `{date}-{task}-odhad.html` | `templates/odhad-template.html` | interní | sazba, sezení, kategorie, nejbližší příklady, nezahrnuje, rizika, kalendář; oranžová hlavička, banner „INTERNÍ" |
| `{date}-{task}-nabidka.html` | `templates/nabidka-template.html` | klient | bez sazby a bez „nezahrnuje"; sezení seskupená do oblastí; vymezení rozsahu jednou větou; petrolejová hlavička |

Mapování na zástupné texty šablon:
- `{{PHASE_ROWS}}` = řádky sezení (název sezení | hodiny p50 | co je na konci ověřené).
- `{{EFFORT_HOURS}}` = p50, `{{RANGE_HOURS}}` = p50–p80, `{{TOTAL_COST}}` = p50 × sazba,
  `{{RANGE_COST}}` = p50–p80 × sazba.
- `{{BUFFER_PCT}}` = (p80 ÷ p50 − 1) v %, `{{BUFFER_REASON}}` = „rozptyl podobných úloh (p80)".
  Žádná další rezerva navíc: p80 už nejistotu obsahuje.
- `{{MULTIPLIER}}` a `{{CALENDAR_HOURS}}` = kalendář z tabulky kategorií (např. „1–9 dní").
- `{{LLM_WALLCLOCK}}` = informativní odhad doby běhu LLM, nefakturuje se.
- `{{LOC}}` = očekávaný rozsah kódu jen pro orientaci; hodiny z něj nepočítej.

Pravidla:
- **Samostatné soubory:** celý obsah `templates/estimate-style.css` vlož do `<style>{{STYLE}}</style>` obou souborů. Žádný externí `<link>`.
- **Stejná čísla, dva pohledy.** Nabídka přeskupí sezení do oblastí (např. Backend, Frontend, Ověření na HW, Předání a nasazení) se stejným součtem.
- **Cena pro klienta:** celková cena a orientační rozsah, nikdy hodinová sazba.
- **Věta o rozsahu (povinná)** v „Řešení v kostce": co nabídka pokrývá, aby se cena nedala číst jako HW, cizí systémy nebo SLA.
- **Dodací lhůta** = kalendář jako rozsah (např. „~1–2 týdny") s poznámkou, že jde o kalendářní okno, ne čistou práci.
- Nahraď každý zástupný text `{{…}}`. Volitelné bloky (journey, reuse badges) vynech, když nesedí.
- Respektuj `--lang`.
- **Kontrola před předáním:** přečti oba soubory a porovnej součty, cenu, rozsah, datum a název. Každý nesoulad oprav a teprve pak předej. Připomeň, že `-odhad.html` je jen interní.

## Co senior nezrychlí (počítej jako sezení)

- Ověření na živém systému nebo HW, cesta na místo
- Rozhodnutí zákazníka nebo kolegy (počítá se sezení po odpovědi, ne čekání)
- Review kolegou a zapracování připomínek
- Nasazení, konfigurace po místech, monitoring
- Přístupy, VPN, credentials
- Koordinace pořadí vydání mezi týmy

## Co LLM pohltí (nepočítej)

- Psaní kódu, testů, šablon, konfigurace, dokumentace
- Průzkum kódu, build a testovací iterace, opravy kompilace
- Testy proti mocku nebo simulátoru spustitelné lokálně
- První vlastní review (`/code-review`)

## Platnost kalibrace

Kalibrace platí pro **seniora, který pracuje s LLM** (Claude Code píše kód). Pro vývojáře,
který píše kód sám, jsou h/sezení vyšší a nejsou změřené — napiš to do odhadu jako riziko.
Kalibraci jednou za čtvrtletí přepočítej postupem v `reference/kalibrace.md`.
