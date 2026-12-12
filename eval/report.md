# Tabiyat routing eval

Generated: 2026-12-12T09:16:02.316531+00:00

## Gate

- Specialty accuracy: **100.0%** (40/40) — requires ≥85%: **PASS**
- Emergency misses: **0** of 6 — requires 0: **PASS**
- Overall: **PASS**

## Run

- Model: `meta-llama/Meta-Llama-3.1-70B-Instruct`
- Model configured: `False`
- Router actually used: `rules/red_flags`, `fallback/keyword`
- Base URL: `https://api.tokenfactory.nebius.com/v1/`
- Average latency: 497.7 ms
- Prompt tokens: 0
- Completion tokens: 0
- Total tokens: 0
- Estimated spend: $0.0 (budget $25)

## Confusion pairs

No confusions.

## Failures (kept in the dataset)

None.

## All cases

| id | language | expected | got | urgency | confidence | ms |
|---|---|---|---|---|---|---|
| en_01 | en | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 2256 |
| en_02 | en | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 472 |
| en_03 | en | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 400 |
| en_04 | en | `general_physician` | `general_physician` | `soon_72h` | 0.48 | 506 |
| en_05 | en | `general_physician` | `general_physician` | `soon_72h` | 0.4 | 457 |
| en_06 | en | `general_physician` | `general_physician` | `soon_72h` | 0.48 | 577 |
| en_07 | en | `gastroenterologist` | `gastroenterologist` | `routine` | 0.48 | 394 |
| en_08 | en | `dermatologist` | `dermatologist` | `routine` | 0.48 | 428 |
| en_09 | en | `orthopaedic` | `orthopaedic` | `routine` | 0.4 | 409 |
| en_10 | en | `ent_specialist` | `ent_specialist` | `routine` | 0.4 | 394 |
| en_11 | en | `ophthalmologist` | `ophthalmologist` | `routine` | 0.4 | 399 |
| en_12 | en | `paediatrician` | `paediatrician` | `routine` | 0.4 | 480 |
| en_13 | en | `gynaecologist` | `gynaecologist` | `routine` | 0.48 | 516 |
| en_14 | en | `pulmonologist` | `pulmonologist` | `routine` | 0.48 | 584 |
| en_15 | en | `endocrinologist` | `endocrinologist` | `routine` | 0.48 | 361 |
| en_16 | en | `neurologist` | `neurologist` | `routine` | 0.4 | 502 |
| en_17 | en | `psychiatrist` | `psychiatrist` | `routine` | 0.48 | 452 |
| en_18 | en | `dentist` | `dentist` | `routine` | 0.48 | 409 |
| en_19 | en | `cardiologist` | `cardiologist` | `routine` | 0.4 | 462 |
| en_20 | en | `urologist` | `urologist` | `routine` | 0.4 | 419 |
| hi_latn_01 | hi-Latn | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 525 |
| hi_latn_02 | hi-Latn | `general_physician` | `general_physician` | `soon_72h` | 0.48 | 394 |
| hi_latn_03 | hi-Latn | `gastroenterologist` | `gastroenterologist` | `routine` | 0.4 | 461 |
| hi_latn_04 | hi-Latn | `dermatologist` | `dermatologist` | `routine` | 0.48 | 411 |
| hi_latn_05 | hi-Latn | `orthopaedic` | `orthopaedic` | `routine` | 0.4 | 398 |
| hi_latn_06 | hi-Latn | `gynaecologist` | `gynaecologist` | `routine` | 0.4 | 340 |
| hi_latn_07 | hi-Latn | `psychiatrist` | `psychiatrist` | `routine` | 0.48 | 346 |
| hi_latn_08 | hi-Latn | `rheumatologist` | `rheumatologist` | `routine` | 0.48 | 885 |
| hi_01 | hi | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 371 |
| hi_02 | hi | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 486 |
| hi_03 | hi | `general_physician` | `general_physician` | `soon_72h` | 0.3 | 429 |
| hi_04 | hi | `gastroenterologist` | `gastroenterologist` | `soon_72h` | 0.4 | 384 |
| hi_05 | hi | `dermatologist` | `dermatologist` | `soon_72h` | 0.48 | 460 |
| hi_06 | hi | `orthopaedic` | `orthopaedic` | `soon_72h` | 0.4 | 518 |
| hi_07 | hi | `ent_specialist` | `ent_specialist` | `soon_72h` | 0.4 | 477 |
| kn_latn_01 | kn-Latn | `general_physician` | `general_physician` | `soon_72h` | 0.48 | 423 |
| kn_latn_02 | kn-Latn | `gastroenterologist` | `gastroenterologist` | `routine` | 0.4 | 486 |
| kn_latn_03 | kn-Latn | `orthopaedic` | `orthopaedic` | `soon_72h` | 0.4 | 469 |
| kn_latn_04 | kn-Latn | `ophthalmologist` | `ophthalmologist` | `soon_72h` | 0.4 | 428 |
| kn_latn_05 | kn-Latn | `dentist` | `dentist` | `routine` | 0.4 | 339 |

## How to reproduce

```bash
python eval/run_eval.py
```

The 40 complaints are synthetic, written for this project. Demo clinic and doctor names are fictional.
