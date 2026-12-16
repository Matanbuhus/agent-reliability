# Supply chain: provenance и SBOM

## Что настроено

- **PyPI**: релиз через GitHub Actions Trusted Publishing (`publish.yml`), плюс
  `actions/attest-build-provenance@v2` (SLSA build provenance) и
  `actions/attest-sbom@v2` с CycloneDX SBOM (`anchore/sbom-action@v0`).
- **npm (`agent-reliability-dsh`)**: `publish.yml` публикует `npm publish --provenance`,
  создаёт build-provenance и SBOM-аттестацию для `*.tgz`. Для запуска workflow
  в настройках GitHub-репозитория нужен secret `NPM_TOKEN` (npm granular token
  с publish-правом).
- Зависимостей у Python-ядра нет (только stdlib), поэтому поверхность supply chain
  минимальна; у npm-плагина зависимостей тоже нет.

## Как проверить

```bash
# GitHub attestations (CLI gh >= 2.50)
gh attestation verify --repo Matanbuhus/agent-reliability dist/agent_reliability_core-*.whl
gh attestation verify --repo Matanbuhus/agent-reliability-dsh agent-reliability-dsh-*.tgz
```

SBOM создаётся в dist/ (core) или корне (plugin) при релизе; его можно сохранить
как артефакт релиза.

## Что ещё стоит добавить

- Хранение SBOM как release asset (после первого прогона workflow);
- `npm ci`/lockfile для воспроизводимости (у плагина зависимостей нет, но
  CI-инструменты фиксируются версиями);
- Проверку подписи/аттестации перед установкой в собственных пайплайнах.
