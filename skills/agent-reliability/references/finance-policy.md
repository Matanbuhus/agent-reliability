# Financial content policy (working checklist)

Not legal advice. Based on the planned Russian register of financial bloggers and
ethics code (Bank of Russia / Izvestia, December 2026; target Q1 2027) as reported by
Incrussia. Rules may change; verify with counsel/regulator before publishing.

**Mandatory rule:** all articles related to finance, trading or the economy (CGT, markets,
macro, crypto, oil/gold, rates, inflation) must carry a short disclaimer + conflict-of-interest
disclosure, even if they are primarily technical. `claims-check --strict` is the pre-publication gate.

## Before publishing content that mentions investing/trading/returns

- Run `python -m prompt_pipeline claims-check --input <file.md> --strict` if `prompt-pipeline` is installed.
- Check manually:
  - [ ] No promise of guaranteed return/profit, no "без риска", no "100% годовых".
  - [ ] No manipulation/FOMO ("успейте", "памп", "только сегодня", "гарантированно вырастет").
  - [ ] No hidden investment recommendation; trading examples are analysis, not advice.
  - [ ] No promotion of illegal/unlicensed financial services.
  - [ ] Conflict of interest disclosed if author has a position/product.
  - [ ] Risk warning and disclaimer present.

## Suggested disclaimer block

> Материал не является индивидуальной инвестиционной рекомендацией. Инвестиции связаны с риском, возможна потеря вложенных средств. Автор может иметь позицию в упомянутых активах; это раскрытие конфликта интересов. Приведённые примеры — для разработки и анализа, а не призыв к сделкам.

## References

- Incrussia: https://incrussia.ru/news/finansovym-blogeram-zapretyat-obeshhat-garantirovannuyu-dohodnost/
- Claims check implementation: `prompt_pipeline/claims_check.py` (patterns + required disclosures).
