# Tabiyat routing eval

Generated: 2026-12-12T10:33:27.994258+00:00

## Gate

- Specialty accuracy: **100.0%** (40/40) — requires ≥85%: **PASS**
- Emergency misses: **0** of 6 — requires 0: **PASS**
- Overall: **PASS**

## Run

- Model: `meta-llama/Meta-Llama-3.1-70B-Instruct`
- Model configured: `False`
- Router actually used: `rules/red_flags`, `fallback/keyword`
- Base URL: `https://api.tokenfactory.nebius.com/v1/`
- Average latency: 266.3 ms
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
| en_01 | en | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 1506 |
| en_02 | en | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 365 |
| en_03 | en | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 465 |
| en_04 | en | `general_physician` | `general_physician` | `soon_72h` | 0.64 | 260 |
| en_05 | en | `general_physician` | `general_physician` | `soon_72h` | 0.58 | 537 |
| en_06 | en | `general_physician` | `general_physician` | `soon_72h` | 0.64 | 496 |
| en_07 | en | `gastroenterologist` | `gastroenterologist` | `routine` | 0.64 | 197 |
| en_08 | en | `dermatologist` | `dermatologist` | `routine` | 0.64 | 200 |
| en_09 | en | `orthopaedic` | `orthopaedic` | `routine` | 0.58 | 332 |
| en_10 | en | `ent_specialist` | `ent_specialist` | `routine` | 0.58 | 230 |
| en_11 | en | `ophthalmologist` | `ophthalmologist` | `routine` | 0.58 | 175 |
| en_12 | en | `paediatrician` | `paediatrician` | `routine` | 0.58 | 143 |
| en_13 | en | `gynaecologist` | `gynaecologist` | `routine` | 0.64 | 168 |
| en_14 | en | `pulmonologist` | `pulmonologist` | `routine` | 0.64 | 156 |
| en_15 | en | `endocrinologist` | `endocrinologist` | `routine` | 0.64 | 165 |
| en_16 | en | `neurologist` | `neurologist` | `routine` | 0.58 | 313 |
| en_17 | en | `psychiatrist` | `psychiatrist` | `routine` | 0.64 | 204 |
| en_18 | en | `dentist` | `dentist` | `routine` | 0.64 | 168 |
| en_19 | en | `cardiologist` | `cardiologist` | `routine` | 0.58 | 162 |
| en_20 | en | `urologist` | `urologist` | `routine` | 0.58 | 163 |
| hi_latn_01 | hi-Latn | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 167 |
| hi_latn_02 | hi-Latn | `general_physician` | `general_physician` | `soon_72h` | 0.64 | 168 |
| hi_latn_03 | hi-Latn | `gastroenterologist` | `gastroenterologist` | `routine` | 0.58 | 156 |
| hi_latn_04 | hi-Latn | `dermatologist` | `dermatologist` | `routine` | 0.64 | 205 |
| hi_latn_05 | hi-Latn | `orthopaedic` | `orthopaedic` | `routine` | 0.58 | 221 |
| hi_latn_06 | hi-Latn | `gynaecologist` | `gynaecologist` | `routine` | 0.58 | 246 |
| hi_latn_07 | hi-Latn | `psychiatrist` | `psychiatrist` | `routine` | 0.64 | 227 |
| hi_latn_08 | hi-Latn | `rheumatologist` | `rheumatologist` | `routine` | 0.64 | 248 |
| hi_01 | hi | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 286 |
| hi_02 | hi | `emergency_department` | `emergency_department` | `emergency` | 0.99 | 152 |
| hi_03 | hi | `general_physician` | `general_physician` | `soon_72h` | 0.3 | 173 |
| hi_04 | hi | `gastroenterologist` | `gastroenterologist` | `soon_72h` | 0.58 | 217 |
| hi_05 | hi | `dermatologist` | `dermatologist` | `soon_72h` | 0.64 | 230 |
| hi_06 | hi | `orthopaedic` | `orthopaedic` | `soon_72h` | 0.58 | 224 |
| hi_07 | hi | `ent_specialist` | `ent_specialist` | `soon_72h` | 0.58 | 274 |
| kn_latn_01 | kn-Latn | `general_physician` | `general_physician` | `soon_72h` | 0.64 | 231 |
| kn_latn_02 | kn-Latn | `gastroenterologist` | `gastroenterologist` | `routine` | 0.58 | 167 |
| kn_latn_03 | kn-Latn | `orthopaedic` | `orthopaedic` | `soon_72h` | 0.58 | 141 |
| kn_latn_04 | kn-Latn | `ophthalmologist` | `ophthalmologist` | `soon_72h` | 0.58 | 286 |
| kn_latn_05 | kn-Latn | `dentist` | `dentist` | `routine` | 0.58 | 228 |

## How to reproduce

```bash
python eval/run_eval.py
```

The 40 complaints are synthetic, written for this project. Demo clinic and doctor names are fictional.
