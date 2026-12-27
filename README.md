<h1 align="center">matikar-ai</h1>

<p align="center">
  <a href="https://huggingface.co/davidmachek/matikar-ai">
    <img src="https://img.shields.io/badge/See_on-Hugging_Face-FFD21E?style=for-the-badge&logo=huggingface&logoColor=FFD21E&labelColor=1f2937" alt="See on Hugging Face">
  </a>
</p>
<p align="center"><b>AI, která se učí počítat matiku</b></p>

<p align="center">
  <a href="#-goal">Cíl</a> ·
  <a href="#-jak-to-vzniklo">Jak to vzniklo</a> ·
  <a href="#-jak-to-funguje">Jak to funguje</a> ·
  <a href="#-kde-se-plete-a-proč">Kde se plete</a> ·
  <a href="#-benchmark">Benchmark</a>
</p>

## Cíl

> Chci z matikáře udělat **velký model, který bude řešit hodně těžké matematické problémy** a **sám si hledat vlastní cesty k úspěchu**.

Nemá jen opakovat naučené postupy. Má zkoušet různé cesty, poznat, že některá nikam nevede, a najít jinou. Zatím je na začátku a učí se základy.

> [!WARNING]
> **Všechny verze jsou beta a upřímně jsou zatím blbé.** Na úkoly z matematiky bych je nepoužíval, slouží jen k experimentování s AI.

## Jak to vzniklo

Sedím si takhle u počítače a vyskočí na mě video o tom, jak **Claude Mythos 5.2** prorazil šifru. Koukám na to a říkám si: proč bych nezkusil taky něco vyřešit sám? Jenže vím, že jsem línej.

A tak mě napadlo udělat si vlastní AI, která bude matematické problémy řešit za mě. Nechtěl jsem ale, aby počítala přes XOR a AND jako normální počítač. Chtěl jsem to udělat jinak.

## Jak to funguje

### 1. Model nepočítá, hádá další token

To je jádro celého projektu. Model dostane kus textu a umí jedinou věc: odhadnout, **jaký token přijde dál**. Nic jiného neumí.

Ukázal jsem mu třeba rozdělaný výpočet `77*4: 7*4=` a zeptal se, co bude dál:

| Další token | Jistota | |
|:---:|---:|:---|
| **`2`** | **100,00 %** | `████████████████████` |
| `3` | 0,00 % | |
| `1` | 0,00 % | |

Je si jistý, že přijde `2`, protože 7 · 4 = **28**. O kus dál, po „píšu 8, držím 2“, vidí `7*4=28, +2=` a předpoví `3`, protože vyjde **30**. Takhle token po tokenu napíše celý postup i výsledek.

### 2. Slovník

Text se krájí na tokeny podle souboru `tokenizer.json`, který má **1024 položek**. Mnoho velkých modelů vezme `77` jako jeden token. Matikář dělá z každé číslice samostatný token:

```text
"77*42"  →  ['7', '7', '*', '4', '2']
```

Bez toho by neviděl jednotlivé řády a sčítání pod sebou by se učil mnohem hůř.

### 3. Co se děje uvnitř

```mermaid
flowchart TD
    A["Text<br/>77*42"] --> B["Tokeny<br/>7 · 7 · * · 4 · 2"]
    B --> C["Tabulka významů<br/>1024 × 512 čísel"]
    C --> D
    subgraph S["8× blok"]
        D["Pozornost"] --> E["Malá síť"]
    end
    E --> F["Pravděpodobnost<br/>pro každý z 1024 tokenů"]
    F -. "přidá token a jede znovu" .-> B
```

## Kde se plete a proč

Stejná otázka, dva modely: **`vyres 3x+5=20`**

| Model | Postup | Výsledek |
|:---|:---|:---:|
| **1.1** (3,7M) | 20 − 5 = 15 → 3x = 15 → „15:3 nevyjde celé, takže 15/3“ | x = 15/3 (incorrect) |
| **1.2.2** (27,8M) | 20 − 5 = 15 → 3x = 15 → „15:3 = 5“ | x = 5 (correct) |

Malý model rovnici zvládl, ale pohořel na dělení. V jednom kroku špatně tipl, že to nevyjde celé, a výsledek už nedopočítal. Nemá se jak zarazit, protože umí jen psát další token.

> [!TIP]
> **Co s tím dělám:** na Kaggle se teď model učí na nových datech. Po výsledku má napsat zkoušku (3 · 5 = 15, 15 + 5 = 20 ✓), a když nesedí, najít chybu a opravit se. Dostane tak druhou šanci, i když v jednom kroku tipne blbě.

## Benchmark

Každý model dostal stejných **900 úloh** ve třech úrovních:

| Základní škola | Střední škola | Vysoká škola |
|:---:|:---:|:---:|
| 360 úloh | 240 úloh | 300 úloh |
| počítání, zlomky, procenta, slovní úlohy | rovnice, mocniny, logaritmy, posloupnosti | derivace, integrály, limity, matice |

<p align="center">
  <img src="assets/benchmark.svg" alt="Graf celkové úspěšnosti všech modelů, hodnoty jsou v tabulce níže" width="100%">
</p>

| | Model | ZŠ | SŠ | VŠ | Celkem | Čas |
|:---:|:---|---:|---:|---:|---:|---:|
| 1. | `matikar-1.1-3.7M` | 74 % | 60 % | 12 % | **49,3 %** | 4 min 20 s |
| 2. | `matikar-1.1.5-3.7M` | 70 % | 60 % | 13 % | **48,4 %** | 4 min 55 s |
| 3. | `matikar-1.2.2-27.8M` | 46 % | 35 % | 11 % | **31,3 %** | 15 min 59 s * |
| 4. | `matikar-1.2.1-27.8M` | 45 % | 33 % | 8 % | **29,4 %** | 23 min 31 s |
| 5. | `matikar-1.0-3.7M` | 41 % | 32 % | 3 % | **26,0 %** | 4 min 5 s |
| 6. | `matikar-1.2-27.8M` | 36 % | 26 % | 8 % | **24,0 %** | 23 min 30 s |
| 7. | `matikar-beta` | 16 % | 6 % | 2 % | **8,6 %** | 1 min 34 s |
| 8. | `matikar-1.1.5-11.9M` | 8 % | 5 % | 5 % | **6,1 %** | 11 min 4 s |

<sub>* Model 1.2.2 běžel sám, ostatní se testovaly po třech naráz. Časy proto nejsou přesně srovnatelné.</sub>

Sám jsem nečekal, že nejlepší bude malý `1.1-3.7M`. 😅

### V čem je který dobrý

| Model | Charakteristika |
|:---|:---|
| `matikar-1.2.2-27.8M` | Nejlepší z velkých modelů, jistý v násobilce a malých číslech |
| `matikar-1.2.1-27.8M` | Nejlepší ve slovních úlohách |
| `matikar-1.2-27.8M` | Nejlepší v derivacích polynomů (společně s 1.2.2) |
| `matikar-1.1.5-3.7M` | Skoro stejně dobrý jako 1.1, lepší v NSD a kvadratických rovnicích |
| `matikar-1.1.5-11.9M` | Nejhorší model, který jsem udělal, umí jen trochu procenta |
| `matikar-1.1-3.7M` | Celkově nejlepší, jistý v základech a rovnicích |
| `matikar-1.0-3.7M` | Slušný na základní škole |
| `matikar-beta` | Umí násobilku a procenta |

---

<p align="center">
  <i>Zkouška: 37 · 4 = 17. Sedí.</i><br/>
  <sub>– matikar-1.1.5-11.9M</sub>
</p>
