# Plan d'implémentation — `template-c`

> Basé sur l'état de l'art [docs/STATE_OF_THE_ART.md](docs/STATE_OF_THE_ART.md), sur le socle de *harness engineering* (`template-base`) et sur les conventions établies par `template-ansible` et `nix-template`.

## 1. Objectif et contrat d'héritage (3 couches)

`template-c` est un template Copier strict pour tout projet **C moderne (C23 par défaut, C17/C11 en option)** (`executable` ou `library`) :

- **Hérite de `template-base`** par superposition Copier sans submodule et avec **zéro conflit de fichiers** (ne touche jamais `AGENTS.md`, `.gitignore`, `.githooks/*`, `lefthook.yml`, `scripts/verify.sh`, `.copier-answers.yml`).
- **Est héritable par des templates spécialisés** (`template-embedded-c`, `template-ebpf-c`, `template-posix-c`, etc.) via des points d'extension additifs dédiés.

| Couche | Fichier de réponses Copier | Rôle |
|---|---|---|
| 1. `template-base` | `.copier-answers.yml` | Harness générique (AGENTS, hooks, worktrees, `verify.sh`) |
| 2. `template-c` | `.copier-answers.c.yml` | Chaîne CMake/Ninja, Nix `flake-parts`, Clang/GCC, sanitizers, SAST, fuzzing |
| 3. `template-<techno>-c` | `.copier-answers.<techno>-c.yml` | Extensions domaine (ex. cross-toolchain embarqué, eBPF, Unity, politiques dédiées) |

### Mécanismes d'héritabilité garantis
1. **Nix `flake-parts` modulaire (`nix/parts/`)** : `flake.nix` importe automatiquement tous les fichiers `nix/parts/*.nix` par ordre lexicographique (`00-harness.nix`, `10-c.nix`, puis `20-<techno>.nix` fourni par un enfant). `00-harness.nix` expose `perSystem.harness.{mkShell,packages,nativeBuildInputs,buildInputs,env,shellHook,hardeningDisable}`.
2. **`CMakePresets.json` composable** : `template-c` gère `cmake/presets/c-base.json` (presets cachés et publics `clang-*`, `gcc-*`). `CMakePresets.json` à la racine l'inclut via `"include": ["cmake/presets/c-base.json"]` afin qu'un enfant puisse ajouter ses propres presets (ex. cross-compilation) par `"inherits"`.
3. **Cibles CMake `INTERFACE` réutilisables** : `cmake/CompilerWarnings.cmake`, `cmake/Hardening.cmake`, `cmake/Sanitizers.cmake`, `cmake/Coverage.cmake`.
4. **Hooks de vérification additifs (`scripts/verify.d/`)** : `scripts/verify-c.sh` exécute ses propres portes puis chaque script exécutable dans `scripts/verify.d/{lint,unit,security,deep}/*.sh`.
5. **Politiques & SAST extensibles (`policy/`)** : `conftest` charge récursivement `policy/*.rego`, `semgrep` charge tous les fichiers `policy/semgrep-*.yml`.
6. **Règles agent & ignore sans collision** : `.agents/stack-c.md` (coexiste avec `.agents/stack-<techno>.md`) et `.gitignore.d/10-c.ignore` (synchronisé idempotemment dans `.git/info/exclude` par `shellHook`).
7. **Option `include_starter_code`** (`bool`, défaut `true`) : permet à un template enfant de désactiver le code d'exemple (`src/`, `include/`, `tests/`, `fuzz/`) pour poser son propre squelette applicatif sans écrasement.

## 2. Variables Copier (`copier.yml`)

- `_subdirectory: template`
- `_templates_suffix: .jinja`
- `_answers_file: .copier-answers.c.yml`
- `project_type`: `executable` | `library` (défaut `executable`)
- `project_name`: `str` validé `^[a-z][a-z0-9_-]*$`
- `c_identifier`: dérivé/validé `^[a-z][a-z0-9_]*$` (préfixe C/include/cible CMake)
- `project_description`: `str`
- `author`: `str` (défaut `Pythonpoison48`)
- `license`: `str` (défaut `MIT`)
- `default_branch`: `str` (défaut `main`)
- `c_standard`: `"23"` | `"17"` | `"11"` (défaut `"23"`)
- `include_starter_code`: `bool` (défaut `true`)
- `ci_provider`: `both` | `github` | `gitlab` | `none` (défaut `both`)
- `binary_cache`: `cachix` | `attic` | `harmonia` | `niks3` | `none` (défaut `cachix`)

## 3. Arborescence du dépôt et des fichiers générés

```text
template-c/
├── copier.yml
├── LICENSE
├── PLAN.md
├── README.md
├── docs/STATE_OF_THE_ART.md
├── .gitignore
├── .github/
│   ├── workflows/test-template.yml
│   └── zizmor.yml
├── tests/test_template.py
└── template/
    ├── {{ _copier_conf.answers_file }}.jinja
    ├── .agents/stack-c.md.jinja
    ├── .clang-format
    ├── .clang-tidy.jinja
    ├── .envrc
    ├── .gitignore.d/10-c.ignore
    ├── .yamllint.yml
    ├── CMakeLists.txt.jinja
    ├── CMakePresets.json.jinja
    ├── LICENSE.jinja
    ├── README.md.jinja
    ├── statix.toml
    ├── flake.nix.jinja
    ├── nix/parts/
    │   ├── 00-harness.nix
    │   └── 10-c.nix.jinja
    ├── cmake/
    │   ├── CompilerWarnings.cmake
    │   ├── Coverage.cmake
    │   ├── Hardening.cmake
    │   ├── SanitizerOptions.cmake
    │   ├── pkgconfig.pc.in.jinja          (si project_type == library)
    │   └── presets/c-base.json.jinja
    ├── include/{{ c_identifier }}/core.h.jinja   (si include_starter_code)
    ├── src/
    │   ├── core.c.jinja                          (si include_starter_code)
    │   └── main.c.jinja                          (si include_starter_code && executable)
    ├── tests/
    │   ├── CMakeLists.txt.jinja                  (si include_starter_code)
    │   └── test_core.c.jinja                     (si include_starter_code, CMocka + --wrap)
    ├── fuzz/
    │   ├── CMakeLists.txt.jinja                  (si include_starter_code)
    │   └── fuzz_core.c.jinja                     (si include_starter_code, libFuzzer)
    ├── policy/
    │   ├── c.rego.jinja
    │   └── semgrep-c.yml
    ├── scripts/
    │   ├── check-nixf.sh
    │   ├── verify-c.sh.jinja
    │   └── verify.d/{lint,unit,security,deep}/.gitkeep
    ├── .github/                                  (si ci_provider in [github, both])
    │   ├── zizmor.yml
    │   ├── actions/setup-nix-c/action.yml.jinja
    │   └── workflows/{ci,lint,unit,security,deep}-c.yml.jinja
    └── .gitlab-ci.yml + .gitlab/ci/c-*.yml       (si ci_provider in [gitlab, both])
```

## 4. Couches de *quality gates* (`./scripts/verify-c.sh`)

Toutes les portes respectent la **règle du succès silencieux** (`PASS [label]` / `FAIL [label]` + diagnostic) et `NIX_ABORT_ON_WARN=true`.

1. **`--lint`** (boucle rapide locale / pre-commit / CI) :
   - Socle Nix/Shell/YAML/CI : `nix fmt -- --fail-on-change` (`nixfmt --strict`, `shfmt`, `taplo`, `clang-format`, `gersemi`), `statix check .`, `deadnix --fail .`, `scripts/check-nixf.sh`, `flake-checker --fail-mode`, `shellcheck --severity=style`, `yamllint -s .`, `betterleaks dir . --redact`, validation CI (`check-jsonschema --builtin-schema gitlab-ci`, `actionlint`, `zizmor --persona=pedantic`).
   - Statique C : génération `build/clang-debug/compile_commands.json`, `clang-tidy` (`WarningsAsErrors: '*'`), `cppcheck --project=build/clang-debug/compile_commands.json --enable=warning,style,performance,portability --error-exitcode=1`, `lizard -l c -C 15` (complexité cyclomatique), plus hooks `scripts/verify.d/lint/*.sh`.
2. **`--unit`** (tests unitaires, couverture et analyseur GCC) :
   - Build & `ctest` sous preset `clang-debug` (`CMocka`, incluant tests unitaires + mock/OOM).
   - Build & `ctest` sous preset `gcc-coverage` + `gcovr` (seuil ligne ≥ 80 %, branche ≥ 70 % sur `src/`).
   - Build sous preset `gcc-analyzer` (`-fanalyzer -Werror` dans `build/gcc-analyzer` isolé de `compile_commands.json` Clang).
   - Hooks `scripts/verify.d/unit/*.sh`.
3. **`--security`** (SAST, durcissement ELF, OPA, SBOM & CVE) :
   - Build durci OpenSSF (`gcc-release-hardened` : `-U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3`, `-fstack-protector-strong`, `-fstack-clash-protection`, `-ftrivial-auto-var-init=zero`, `-fstrict-flex-arrays=3`, `-fPIE -pie`, `-Wl,-z,relro,-z,now,-z,noexecstack`).
   - Audit ELF via `checksec --format=json --file=...` validé par `conftest test --policy policy` (vérifie Full RELRO, NX, PIE, Canary).
   - `semgrep` sur tous les `policy/semgrep-*.yml` (API bannies `gets`, `strcpy`, `sprintf`, `strcat`, `scanf %s`, `system`).
   - `conftest test --policy policy` sur `CMakePresets.json` et résultats `checksec`.
   - `syft dir:. -o cyclonedx-json=sbom-c.cdx.json` + `trivy fs` (vulnérabilités, secrets, misconfig).
   - Hooks `scripts/verify.d/security/*.sh`.
4. **`--deep`** (alias `--sanitizers` / `--fuzz` / `--abi`) :
   - Preset `clang-asan-ubsan` (`-fsanitize=address,undefined -fno-sanitize-recover=all`, `ASAN_OPTIONS=detect_leaks=1:strict_string_checks=1`, `UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1`).
   - Preset `clang-tsan` (`-fsanitize=thread`).
   - `valgrind --leak-check=full --error-exitcode=1` sur les tests du preset `clang-debug` (détection lectures non initialisées).
   - Smoke fuzzing `libFuzzer` (`-max_total_time=10` sur `fuzz_core`).
   - Si `project_type == library` : génération baseline ABI avec `abidw` (`libabigail`).
   - Hooks `scripts/verify.d/deep/*.sh`.
5. **`--all`** : exécute `--lint`, `--unit`, `--security`, `--deep`.

## 5. Paquets Nix vérifiés (`nixos-unstable`)

- `00-harness.nix` : `actionlint`, `betterleaks`, `check-jsonschema`, `conftest`, `deadnix`, `flake-checker`, `jq`, `lefthook`, `nixf`, `nixfmt`, `semgrep`, `shellcheck`, `shfmt`, `statix`, `taplo`, `trivy`, `yamllint`, `zizmor`.
- `10-c.nix` : `cmake`, `ninja`, `pkgconf`, `gcc15`, `llvmPackages_21.clang`, `clang-tools`, `gersemi`, `cppcheck`, `cmocka`, `gcovr`, `python3Packages.lizard`, `valgrind`, `checksec`, `libabigail`, `syft`, `cbmc` — avec `harness.hardeningDisable = [ "fortify" ];` dans le `devShell` pour préserver les builds `-O0` et ASan.
- `treefmt` : `programs.nixfmt` (`strict = true`), `programs.shfmt`, `programs.taplo`, `programs.clang-format`, `settings.formatter.gersemi`.

## 6. Plan de tests et validation (`tests/test_template.py`)

1. Rendu `executable` (`ci_provider=both`, `c_standard=23`) et vérification complète de l'arborescence.
2. Rendu `library` (`ci_provider=none`, `c_standard=17`) et vérification de `pkgconfig.pc.in`, `include/`, absence de `src/main.c` et des dossiers CI.
3. Rendu `include_starter_code=false` et vérification de l'absence des fichiers starter.
4. **Test de superposition 2 couches** : `template-base` + `template-c` sans conflit, `.copier-answers.yml` et `.copier-answers.c.yml` présents.
5. **Test d'héritage 3 couches** : ajout simulé d'un enfant (`nix/parts/20-embedded.nix`, `scripts/verify.d/lint/50-embedded.sh`, `policy/embedded.rego`, `.agents/stack-embedded.md`, `.gitignore.d/20-embedded.ignore`) + validation réelle via `nix flake update`, `nix flake check`, `./scripts/verify-c.sh --lint`, `--unit`, `--security`, `--deep`.
