## Table 6. External validation against real GDPR enforcement fines (N=13, GDPR-only; see research/enforcement_cases.py for scope limits)

Spearman rho, hybrid engine score vs log10(fine): -0.325 (p=0.279)
Spearman rho, rules-only score vs log10(fine): -0.331 (p=0.270)

| case                                     |   year |   fine_eur_m |   hybrid_score | hybrid_level   |   rules_only_score |
|:-----------------------------------------|-------:|-------------:|---------------:|:---------------|-------------------:|
| Meta Platforms Ireland — EU-US transfers |   2023 |      1200    |           26.9 | Low            |                 28 |
| Amazon Europe Core — behavioural ads     |   2021 |       746    |           55.8 | Medium         |                 45 |
| TikTok Technology — EU-China transfers   |   2025 |       530    |           26.9 | Low            |                 28 |
| Instagram (Meta) — children's accounts   |   2022 |       405    |           81.9 | High           |                 90 |
| Meta Platforms Ireland — ads legal basis |   2023 |       390    |           53   | Medium         |                 45 |
| TikTok Technology — children's accounts  |   2023 |       345    |           81.9 | High           |                 90 |
| LinkedIn Ireland — ad profiling          |   2024 |       310    |           53   | Medium         |                 45 |
| Uber — driver data transfer to US        |   2024 |       290    |           59   | Medium         |                 58 |
| WhatsApp Ireland — transparency          |   2021 |       225    |           15.8 | Low            |                 25 |
| Google — cookie consent                  |   2021 |       150    |           75   | High           |                 65 |
| Shein (Infinite Styles) — cookie consent |   2025 |       150    |           55.8 | Medium         |                 45 |
| Criteo — ad-tech consent                 |   2023 |        40    |           72.5 | High           |                 65 |
| H&M — employee data (Nuremberg)          |   2020 |        35.25 |           69.6 | High           |                 60 |