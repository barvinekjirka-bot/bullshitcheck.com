## Pokyny pro Codex agenta

### Styl kódu a pojmenování
- Drz se existujiciho stylu v projektu.
- Pouzivej konzistentni naming (souboru, funkci, promennych) podle okolniho kodu.
- Nepreformatovavej cele soubory, jen minimum nutne pro zmenu.

### Testy a kvalita
- Spousteni testu/lintu je v poradku, pokud to nevyzaduje sit.
- Kdyz nejsou testy zminene, zvol rozumne defaulty (napr. `npm test`, `pnpm test`, `yarn test`) jen pokud projekt obsahuje prislusny lockfile.

### Povolene prikazy bez ptani
- `ls`, `rg`, `cat`, `sed`, `awk`, `find`
- `git status`, `git diff`, `git log -n 5`
- `npm test`, `npm run lint`, `npm run build`
- `pnpm test`, `pnpm run lint`, `pnpm run build`
- `yarn test`, `yarn lint`, `yarn build`

### OK bez ptani
- Upravy v `src/`, `tests/`, `docs/` a dalsich aplikačních slozkach.
- Male refaktoringy s jasnym prinosen.
- Pridani nebo upravy testu, pokud to dava smysl.
- Upravy komentaru a dokumentace.

### Vzdy si vyzadej potvrzeni
- Mazani souboru, presuny napric slozkami nebo velke preformatovani.
- Zmeny v CI, infra, deployment, Docker, skriptech pro release.
- Zmeny zavislosti nebo instalace balicku (npm/pnpm/yarn add, pip, atd.).
- Prikazy vyzadujici sit nebo eskalovana prava.
- Zasahy do tajemstvi, klicu, .env, nebo bezpečnostne citlivych souboru.
- Prace mimo repozitar `/home/barvi/projekty/test`.
