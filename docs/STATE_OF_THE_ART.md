# État de l'art 2025–2026 — Langage C (C11/C17/C23) et Architecture de Harness Héritable (`template-c`)

> **Portée du document** : Analyse technique de référence (2025–2026) pour concevoir un template Copier strict et héritable (`template-c`), superposé à `template-base` et extensible par des templates enfants spécialisés (`template-embedded-c`, `template-ebpf-c`, `template-kernel-c`).
>
> **Périmètre cible** : Systèmes modernes, bibliothèques C (statiques et partagées) et applications CLI en C11, C17 et C23.
>
> **Conventions** : Ce rapport distingue explicitement les **outils CLI open-source prêts pour la production** (vérifiés sur Nixpkgs ou builds standards) des **outils commerciaux, d'entreprise ou de recherche académique**.

---

## 1. Synthèse exécutive

En 2025–2026, l'écosystème C ne repose plus sur la seule discipline manuelle du développeur. La pression réglementaire (EU Cyber Resilience Act, recommandations CISA/NSA/Maison-Blanche sur la sûreté mémoire) et l'essor des agents IA de génération de code imposent une **défense en profondeur automatisée** : compilateurs modernes en mode strict, analyseurs statiques complémentaires, durcissement binaire systématique, sanitizers, fuzzing continu et vérification formelle ciblée.

### Maturité par discipline (2025–2026)

| Discipline | Maturité open-source | Disponibilité Nixpkgs | Niveau d'automatisation IA | Constat clé 2025–2026 |
| :--- | :--- | :--- | :--- | :--- |
| **Build & reproductibilité** | Très élevée | Complète | Élevé (`CMakePresets.json` v10) | CMake 3.31/4.0 + Ninja + Nix dominent les architectures héritables. |
| **Compilateurs & linting** | Très élevée | Complète | Très élevé | Dualité GCC 15/16 + Clang 20/21 ; `clang-tidy` reste le socle sémantique. |
| **Analyse statique avancée** | Élevée | Très bonne | Élevé (SARIF unifié) | `cppcheck` 2.16+ et GCC 15+ émettent du SARIF natif ; `CodeChecker` unifie l'agrégation. |
| **Sécurité SAST & Hardening** | Élevée (Hardening) / Moyenne (SAST C) | Très bonne | Élevé | Guide OpenSSF (`_FORTIFY_SOURCE=3`, `fstrict-flex-arrays=3`) mature ; Semgrep reste limité en C pur. |
| **Dynamique, Tests & Couverture** | Très élevée | Complète | Très élevé | ASan/UBSan/TSan + `CMocka` + MC/DC natif (GCC 14+ / Clang 18+ / `gcovr` 8+). |
| **Fuzzing & Mutation** | Élevée (Fuzzing) / Moyenne (Mutation) | Partielle | Élevé (Fuzz) / Moyen (Mutation) | `libFuzzer` (interface) + `AFL++` (moteur) ; `Mull` absent de Nixpkgs amont. |
| **Vérification formelle** | Élevée (ciblée) | Bonne (`frama-c`, `cbmc`, `klee`) | Moyen (coût de spécification) | `CBMC` 6.x et `Frama-C` 32–34 prouvent les parseurs critiques ; `Fil-C` et `-fbounds-safety` progressent vite. |
| **Supply Chain & SBOM** | Moyenne | Complète (`syft`, `trivy`) | Élevé via Nix | Le C n'a pas de lockfile standard ; Nix comble ce vide pour le CRA. |

### Ruptures structurantes 2025–2026

1. **Bascule vers C23 (ISO/IEC 9899:2024)** :
   - **GCC 15** (2025) fixe le standard par défaut à `-std=gnu23`. **GCC 16** (2026) étend `_BitInt(N)` à RISC-V, ARM, S/390 et LoongArch et généralise l'attribut `counted_by` aux pointeurs de tableaux dynamiques dans les structures.
   - **Clang 19 à 22** fournit un support complet de C23 (`nullptr`, `constexpr` pour objets, `typeof` / `typeof_unqual`, `_BitInt(N)`, `#embed`, `<stdckdint.h>`, mots-clés natifs `bool`/`true`/`false`, et `void f()` équivalent strict à `void f(void)`).
   - **Impact template** : `template-c` adopte **C23 par défaut** (configurable en `c17` ou `c11` pour les cibles enfants embarquées anciennes).
2. **Montée en puissance de `-fanalyzer` et du SARIF natif** :
   - **GCC 15/16** ajoute la sortie multi-flux `-fdiagnostics-add-output=sarif`, qui produit des rapports SARIF sans perdre la sortie texte console.
   - **Cppcheck 2.16–2.19** intègre `--output-format=sarif` nativement et le niveau `--check-level=reduced|normal|exhaustive`.
   - **LLVM 20–22** stabilise progressivement l'export SARIF de `clang-tidy` (`-sarif-export`), complété par `CodeChecker` 6.25/6.26.
3. **Durcissement compilateur de nouvelle génération (OpenSSF)** :
   - Généralisation de `-U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3`, `-fstrict-flex-arrays=3`, `-ftrivial-auto-var-init=zero`, de l'attribut `counted_by` (partagé entre Linux, GCC 15/16 et Clang), de `-fhardened` (GCC 14+) et de l'intégration progressive de **`-fbounds-safety`** dans LLVM amont.
   - Protection matérielle du flot de contrôle : `-fcf-protection=full` (Intel CET sur x86_64), `-mbranch-protection=standard` (PAC/BTI sur AArch64), Clang CFI (`-fsanitize=cfi`) et ShadowCallStack.
4. **Couverture MC/DC accessible en open-source** :
   - **GCC 14+** (`-fcondition-coverage`) et **Clang 18+** (`-fcoverage-mcdc`) démocratisent la couverture MC/DC, exploitée directement par **`gcovr` 8+** (`--fail-under-condition`) et `llvm-cov --show-mcdc`.
5. **Exigences SBOM et conformité EU CRA (2024–2027)** :
   - Les produits intégrant du code C doivent produire un SBOM exploitable (CycloneDX), prouver le durcissement binaire et suivre les vulnérabilités (CVE) de bout en bout.
6. **Impératif du Harness Engineering pour les agents IA** :
   - Les benchmarks 2025–2026 (`CyberSecEval 4`, `SecVulEval`, `CWEval`, `LLM-CSEC`) confirment que **12 % à 65 %** du code C généré par des LLM contient des failles (CWE-120, CWE-190, CWE-416, CWE-476). Les consignes textuelles ne suffisent pas : seule une chaîne de portes déterministes (silencieuses en cas de succès, concises en cas d'échec) rend un agent fiable en C.

---

## 2. Taxonomie détaillée (8 catégories)

### Catégorie 1 — Build systems, gestion des dépendances, reproductibilité Nix et formatage

#### Comparaison des systèmes de build (CMake vs Meson vs Ninja)

- **CMake (3.31 / 4.0) + Ninja + `CMakePresets.json` (v8/v9/v10)** :
  - *CMake 3.31* introduit le support de `$comment` (Presets v10), une cible `codegen` dédiée et la vérification TLS par défaut.
  - *CMake 4.0* supprime la compatibilité avec les politiques antérieures à CMake 3.5 et impose des `CMakeLists.txt` modernes propres.
  - *`CMakePresets.json` v8–v10* offre `$schema` (v8), l'expansion de macros dans `include` (v9), `$comment` (v10), ainsi que l'héritage multiple (`inherits`) et l'inclusion modulaire de fichiers (`include`).
  - **Ninja** sert de générateur unique pour des builds incrémentaux rapides et une génération native de `compile_commands.json` (`CMAKE_EXPORT_COMPILE_COMMANDS=ON`).
- **Meson (1.7 / 1.8) + Ninja** :
  - Syntaxe déclarative plus lisible que CMake, génération automatique de `compile_commands.json`, gestion native des sanitizers (`-Db_sanitize=address,undefined`) et des wraps (`subprojects/`).
  - Meson 1.7/1.8 améliore l'introspection de cibles et les intégrations Wayland/Android/Rustdoc.
  - **Limites pour l'héritabilité de `template-c`** : Meson offre moins de maturité sur les toolchains bare-metal propriétaires (SDK MCU, CMSIS, Zephyr, linker scripts complexes) et ne dispose pas d'un équivalent standardisé multi-IDE/multi-couches aussi souple que `CMakePresets.json` + `include` pour composer un template parent et un template enfant.
- **Make + `bear`** :
  - À éviter comme build principal dans `template-c` (fragilité des dépendances de headers, portabilité faible). `bear` (`pkgs.bear`) reste utile uniquement comme outil de secours pour intercepter un build legacy tiers et extraire `compile_commands.json`.

> **Décision d'architecture pour `template-c`** : Standardiser sur **CMake (>= 3.31) + Ninja + `CMakePresets.json` (version 10)**. Ce choix garantit l'héritabilité directe vers `template-embedded-c` (fichiers `CMAKE_TOOLCHAIN_FILE`, cross-compilation ARM/RISC-V) et `template-ebpf-c` (cibles custom `clang -target bpf` aux côtés de l'espace utilisateur C). Meson reste une alternative documentée si un projet autonome cible exclusivement l'écosystème Freedesktop/Linux.

#### Gestion des dépendances

En C, aucun gestionnaire universel ne s'impose. `template-c` applique une hiérarchie stricte orientée reproductibilité :

1. **Priorité 1 — Nix + `pkg-config` (`pkgconf`) / CMake `find_package()`** : Les dépendances C sont déclarées dans `flake.nix` (`buildInputs`) et résolues hors-ligne par `pkg-config` ou `find_package(Pkg CONFIG REQUIRED)`. Cela élimine tout téléchargement réseau pendant la compilation et garantit la traçabilité SBOM.
2. **Priorité 2 — Consommateurs hors-Nix** : Le `CMakeLists.txt` expose uniquement des appels standards `find_package()` / `pkg_check_modules()` sans couplage à Nix. Un consommateur externe peut fournir les dépendances via le système, **Conan 2** ou **vcpkg** (via un preset utilisateur `CMakeUserPresets.json` non versionné).
3. **Interdit par défaut dans le harness strict** : `FetchContent` réseau non épinglé (brise les builds Nix sandboxés et la reproductibilité hors-ligne).

#### `compile_commands.json` : pivot des outils et des agents IA

`compile_commands.json` pilote `clangd`, `clang-tidy`, `cppcheck`, `CodeChecker` et `include-what-you-use`.
- **Règle d'or** : Générer `compile_commands.json` depuis un preset **Clang** dédié (`build/clang-dev/compile_commands.json`) et créer un lien symbolique ou pointer explicitement `-p build/clang-dev`.
- **Piège majeur (mélange GCC/Clang)** : Si `compile_commands.json` provient d'un build GCC contenant `-fanalyzer`, `-fdiagnostics-add-output=sarif`, `-fhardened` ou `-Wlogical-op`, alors `clang-tidy` et `clangd` échouent sur des flags inconnus. Il faut toujours séparer les répertoires de build par compilateur (`build/clang-*` vs `build/gcc-*`).

#### Formatage et `treefmt-nix`

- **`clang-format`** (`pkgs.clang-tools`) : Standard incontesté pour `.c` et `.h`. Configuration versionnée dans `.clang-format` à la racine.
- **`gersemi`** (`pkgs.gersemi`) : Formateur CMake moderne, déterministe (style *Black*), activement maintenu en 2025–2026. Il remplace **`cmake-format`** (`pkgs.cmake-format`), moins maintenu et plus verbeux à configurer.
- **`treefmt-nix`** : Orchestre `programs.clang-format.enable = true;` et `programs.gersemi.enable = true;` dans un point d'entrée unique (`treefmt --fail-on-change`), consommé aussi bien par `lefthook`, `scripts/verify.sh` que par `nix flake check`.

#### Builds reproductibles et piège critique du `cc-wrapper` Nix

- **Reproductibilité binaire** :
  - Activer `-ffile-prefix-map=${CMAKE_SOURCE_DIR}=.` et `-ffile-prefix-map=${CMAKE_BINARY_DIR}=build` (équivalent combiné de `-fdebug-prefix-map` et `-fmacro-prefix-map`) pour supprimer les chemins absolus dans `__FILE__` et les symboles DWARF.
  - Respecter `SOURCE_DATE_EPOCH` (défini automatiquement dans les dérivations Nix) pour stabiliser `__DATE__` et `__TIME__` (ou interdire ces macros via `-Werror=date-time`).
  - Utiliser des archives statiques déterministes (`ar rcD` ou `ranlib -D`) et un build-id déterministe (`-Wl,--build-id=sha1` ou `none`).
- **Piège critique Nixpkgs (`NIX_HARDENING_ENABLE`)** :
  - Par défaut, le `cc-wrapper` de `pkgs.stdenv` injecte des flags de durcissement, dont **`fortify`** (`-O2 -D_FORTIFY_SOURCE=2`).
  - Conséquence directe : un preset de debug (`-O0`) ou de sanitizers (`ASan`/`UBSan`) échoue ou se comporte de manière incohérente sous `nix develop` (`_FORTIFY_SOURCE requires compiling with optimization`).
  - **Solution impérative dans `template-c`** : Définir `hardeningDisable = [ "fortify" ];` (ou `[ "all" ]`) dans le `devShell` de `nix/parts/c.nix`, et gérer explicitement les flags de durcissement dans `cmake/Hardening.cmake` selon le preset (`dev`/`asan` vs `release-hardened`). Dans la dérivation Nix de production (`packages.default`), laisser le durcissement Nix actif ou aligné sur OpenSSF (`_FORTIFY_SOURCE=3`).

---

### Catégorie 2 — Compilateurs, flags stricts et linting sémantique

#### Stratégie bi-compilateur (Clang + GCC)

Un template C de référence ne se limite pas à un seul compilateur :
- **Clang (20/21/22)** : Diagnostics très lisibles (optimaux pour un agent IA), source de vérité pour `compile_commands.json`, `clang-tidy`, `libFuzzer`, `MSan`, `RTSan`, `TySan`, `-fsanitize=cfi`, et `-fbounds-safety`.
- **GCC (15/16)** : Compilateur de référence Linux/embarqué, moteur `-fanalyzer` natif en C, `-fhardened`, support glibc `_FORTIFY_SOURCE=3`, `-fcondition-coverage` (MC/DC) et détection de classes de bugs distinctes (`-Wlogical-op`, `-Wduplicated-branches`, `-Wformat-truncation=2`).

#### Jeu de flags stricts recommandé

| Groupe | Flags | Effet de sûreté |
| :--- | :--- | :--- |
| **Socle commun (GCC + Clang)** | `-std=c23 -Wall -Wextra -Wpedantic -Werror` | Standard strict, promotion de tout warning en erreur en CI/preset strict. |
| **Types & conversions** | `-Wconversion -Wsign-conversion -Wdouble-promotion -Wcast-align=strict -Wcast-qual` | Détecte les troncatures silencieuses et mélanges signé/non-signé (`size_t` vs `int`). |
| **Prototypes & portée** | `-Wstrict-prototypes -Wold-style-definition -Wmissing-prototypes -Wshadow -Wundef` | Interdit les déclarations implicites, masquages de variables et macros non définies. |
| **Mémoire & chaînes** | `-Wformat=2 -Werror=format-security -Wnull-dereference -Wvla -Wwrite-strings` | Bloque les format strings vulnérables, déréférencements nuls évidents et VLA sur pile. |
| **Flot de contrôle** | `-Wimplicit-fallthrough -Wswitch-enum -Wswitch-default -Wuninitialized` | Force l'exhaustivité des `switch` et prévient les chutes accidentelles. |
| **Spécifiques GCC** | `-Wduplicated-cond -Wduplicated-branches -Wlogical-op -Wformat-overflow=2 -Wformat-truncation=2 -Wtrampolines` | Détecte les branches dupliquées, confusions `&&`/`&` et débordements `snprintf`. |
| **Spécifiques Clang** | `-Wshorten-64-to-32 -Wcomma -Wconditional-uninitialized -Wthread-safety` | Resserre les conversions 64->32 bits et active l'analyse d'annotations mutex. |
| **Reproductibilité** | `-Werror=date-time` | Empêche l'utilisation de `__DATE__` et `__TIME__` non déterministes. |

*(Note : En développement local interactif, on peut exposer une option CMake `ENABLE_WERROR=ON` par défaut en CI et désactivable ponctuellement par l'humain, mais toujours `ON` dans les portes de vérification des agents IA.)*

#### `clang-tidy` pour du C pur

`clang-tidy` (fourni par `pkgs.clang-tools`) constitue le linter sémantique principal de `template-c`.
- **Familles de règles recommandées en C pur** :
  - `bugprone-*` : bugs subtils (sizeof sur pointeur, copies mémoire erronées, branches identiques, conversions `time_t` Y2038).
  - `cert-*` : règles alignées sur SEI CERT C (`cert-err33-c` retour non vérifié, `cert-err34-c` `atoi`/`atof` interdits au profit de `strtol`, `cert-msc30-c`/`cert-msc50-cpp` `rand()` interdit, `cert-env33-c` `system()` interdit).
  - `clang-analyzer-*` : intégration directe du moteur symbolique Clang Static Analyzer (null-deref, UAF, fuites, divisions par zéro).
  - `misc-*`, `performance-*`, `portability-*`, `readability-*` : qualité, portabilité et conventions de nommage (`readability-identifier-naming`).
- **Exclusions indispensables en C** :
  - Exclure les groupes C++ inutiles ou bruyants : `-llvmlibc-*`, `-altera-*`, `-fuchsia-*`, `-google-*`, `-objc-*`, `-cppcoreguidelines-*`, `-modernize-*`, `-hicpp-*`, `-readability-magic-numbers` (souvent ajusté selon les constantes autorisées), `-bugprone-easily-swappable-parameters` (trop de faux positifs sur les API C classiques).
- **Attention aux headers `.h`** : `clang-tidy` peut interpréter un fichier `.h` isolé comme du C++ s'il ne figure pas dans `compile_commands.json`. Utiliser `HeaderFilterRegex: '^(include|src)/'` et lancer `clang-tidy` sur les fichiers `.c` de la base de compilation.
- **Auto-fix et SARIF** :
  - Supporte `--fix` (à utiliser avec prudence sur le C à cause des macros ; ne jamais exécuter `--fix` en aveugle en CI).
  - Pour SARIF : `-sarif-export=<file>` (LLVM 20–22+) ou conversion via `clang-tidy-sarif` / `CodeChecker`.

#### `include-what-you-use` (IWYU)

- **Versionnement strict** : IWYU est couplé version par version à Clang : **IWYU 0.23 = Clang 19**, **IWYU 0.24 = Clang 20**, **IWYU 0.25 = Clang 21**. Sous Nixpkgs, utiliser impérativement le couple aligné (`pkgs.include-what-you-use` aligné sur le `llvmPackages` choisi).
- **Usage** : Piloté par `iwyu_tool.py -p build/clang-dev` et corrigé via `fix_includes.py`.
- **Verdict pour `template-c`** : Utile pour assainir les headers publics des bibliothèques (`project_type == "library"`), mais **sujet aux faux positifs avec les headers POSIX/glibc** (`<stdint.h>` vs `<bits/...>`). À intégrer comme **porte optionnelle / informative** (`--iwyu`), jamais comme blocage pré-commit par défaut.

---

### Catégorie 3 — Analyse statique avancée, détection de bugs et métriques

#### Outils open-source prêts pour la production

1. **`cppcheck` (2.16 – 2.19, `pkgs.cppcheck`)** :
   - **Forces** : Analyse par flux de données bidirectionnel rapide, complémentaire de Clang/GCC, indépendante de l'AST LLVM.
   - **Nouveautés 2025–2026** : Sortie **SARIF native** (`--output-format=sarif` depuis 2.16), contrôle de profondeur (`--check-level=exhaustive|normal|reduced`), vérification `staticFunction` pour le linkage interne C (2.17), vérification d'initialisation d'unions (2.19).
   - **Invocation recommandée** :
     `cppcheck --project=build/clang-dev/compile_commands.json --enable=warning,style,performance,portability --inconclusive --check-level=normal --inline-suppr --error-exitcode=1 --suppress=missingIncludeSystem`
   - **Addons MISRA / CERT** : L'addon open-source `--addon=misra` vérifie une grande partie des règles décidables MISRA C, mais nécessite un fichier externe de textes de règles (pour des raisons de licence MISRA). La couverture complète MISRA C:2025 et CERT requiert **Cppcheck Premium** (commercial).

2. **GCC `-fanalyzer` (GCC 14 / 15 / 16, `pkgs.gcc`)** :
   - **Forces** : Analyse symbolique interprocédurale taillée spécifiquement pour le **C** (fuites `malloc`/`fopen`/descripteurs de fichiers, double-free, UAF, déréférencements nuls, débordements, entrées contaminées avec `-Wanalyzer-tainted-*`).
   - **Nouveautés 2025–2026** : En GCC 15/16, `-fdiagnostics-add-output=sarif` génère un fichier `.sarif` par unité de traduction en parallèle de la compilation. GCC 16 améliore aussi le support C++ embryonnaire et la précision de l'analyseur.
   - **Coût** : Multiplie le temps de compilation par 2× à 5×. À isoler dans un preset CMake dédié (`gcc-analyzer`), lancé lors de la porte `--security` et en CI.

3. **Clang Static Analyzer (`scan-build` & `CodeChecker` 6.25/6.26, `pkgs.codechecker`)** :
   - `scan-build` est l'outil historique de capture rapide.
   - **`CodeChecker`** (Ericsson, Apache-2.0) est la référence 2025–2026 pour orchestrer **Clang Static Analyzer + `clang-tidy` + `cppcheck`** sur une base `compile_commands.json`, dédupliquer les alertes, comparer les régressions entre commits (`CodeChecker cmd diff`) et exporter en **SARIF** ou HTML sans serveur requis (`CodeChecker parse -e sarif`).

4. **Meta `Infer` (`pkgs.infer`)** :
   - Analyseur interprocédural par logique de séparation et bi-abduction (très fort sur les fuites mémoire et déréférencements nuls à travers plusieurs fichiers).
   - **Limites** : Empreinte lourde (OCaml + fork Clang interne), sensibilité aux flags GCC/C23 récents. À réserver aux audits CI avancés plutôt qu'au socle léger par défaut.

5. **`flawfinder` (`pkgs.flawfinder`) et `splint` (`pkgs.splint`)** :
   - **`flawfinder`** : Scanner lexical Python (mappe sur CWE, supporte `--sarif`). Très rapide, mais aveugle au flux de contrôle et aux types (beaucoup de faux positifs et de faux négatifs). Rôle limité à un contrôle d'hygiène secondaire ou redondant avec Semgrep.
   - **`splint`** : **Obsolète / non maintenu**. Ne supporte ni C11, ni C17, ni C23, ni la plupart des extensions système modernes. **À exclure explicitement de `template-c`**.

6. **Métriques de complexité (`lizard`, `pmccabe`)** :
   - **`lizard`** (`pkgs.python3Packages.lizard`) : Calcule la complexité cyclomatique (CCN), le nombre de lignes (NLOC) et le nombre de paramètres sans nécessiter de prétraitement ni de headers. Idéal comme garde-fou anti-spaghetti contre le code verbeux des LLM (`lizard -C 15 -L 80 -a 6 -w src/`).
   - **`pmccabe`** (`pkgs.pmccabe`) : Utilitaire C léger dédié à la complexité de McCabe ; plus minimaliste que `lizard`, mais sans seuil multi-métriques ni support multi-langages.

7. **Stabilité ABI (`libabigail` vs `abi-dumper`) — indispensable pour `project_type == "library"`** :
   - **`libabigail`** (`pkgs.libabigail`, outils `abidw` et `abidiff`) : Standard de facto de l'écosystème Linux (Red Hat, Fedora, noyau). Extrait la représentation XML de l'ABI d'une bibliothèque ELF compilée avec DWARF (`-g`) et détecte toute rupture ABI (changement de taille de `struct`, réordonnancement de champs, modification de signature ou disparition de symbole).
   - **`abi-dumper` + `abi-compliance-checker`** (`pkgs.abi-dumper`, `pkgs.abi-compliance-checker`) : Alternative mature générant des rapports HTML détaillés, plus verbeuse que `abidiff` en CI CLI.
   - **Verdict** : Retenir **`libabigail` (`abidw` / `abidiff`)** pour la porte `--abi` de `template-c`.

#### Outils commerciaux et d'entreprise (hors socle open-source par défaut)

| Outil | Force principale | Conformité & SARIF | Cas d'usage |
| :--- | :--- | :--- | :--- |
| **PVS-Studio** | Très faible taux de faux positifs, logique subtile et bugs copier-coller. | MISRA C, CERT C, CWE, SARIF natif. | Équipes industrielles C/C++ (licence gratuite possible pour projets OSS). |
| **Black Duck Coverity** (ex-Synopsys) | Analyse interprocédurale massive sur millions de LOC. | MISRA, CERT, ISO 26262, SARIF. | Entreprises, défense, automobile, Scan gratuit pour OSS (Coverity Scan). |
| **Parasoft C/C++test** | Suite intégrée (SAST + tests unitaires + couverture + traçabilité). | MISRA C:2023/2025, CERT, DO-178C, SARIF. | Systèmes critiques certifiés. |
| **MathWorks Polyspace** / **AbsInt Astrée** | Interprétation abstraite prouvant l'absence d'erreurs runtime (RTE). | DO-178C, ISO 26262, MISRA C:2023/2025. | Aéronautique, ferroviaire, automobile critique (cible `template-embedded-c` certifié). |
| **PC-lint Plus** (Vector/Gimpel) | Référence historique pour la conformité MISRA stricte. | MISRA C:2023/2025, CERT, SARIF. | Embarqué critique. |

---

### Catégorie 4 — Sécurité SAST, durcissement binaire, Policy-as-Code, Secrets et Supply Chain

#### Durcissement compilateur et éditeur de liens (socle OpenSSF 2025–2026)

Les builds de production (`release-hardened`) appliquent les recommandations du *OpenSSF Compiler Options Hardening Guide for C and C++* :

- **Fortification mémoire et tableaux flexibles** :
  - `-O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3` : active la détection dynamique de taille d'objet (`__builtin_dynamic_object_size`) dans la glibc. Le `-U` préalable évite les conflits de redéfinition avec les toolchains de distribution.
  - `-fstrict-flex-arrays=3` : seul `[]` (C99+) est reconnu comme tableau flexible ; `[0]` et `[1]` redeviennent des tableaux bornés stricts.
  - Attribut `counted_by` (`__attribute__((counted_by(len)))`) : lie un tableau flexible (ou un pointeur sous GCC 16 / Clang `-fbounds-safety`) à son champ compteur pour les contrôles dynamiques.
- **Initialisation automatique et pile** :
  - `-ftrivial-auto-var-init=zero` : initialise à zéro toute variable automatique non initialisée (coût CPU typique < 1 %, élimine une classe entière de fuites d'informations pile).
  - `-fstack-protector-strong` : canaris de pile sur les fonctions à risque.
  - `-fstack-clash-protection` : sondage de pages de pile pour empêcher le saut par-dessus la page de garde.
- **Intégrité du flot de contrôle (CFI)** :
  - x86_64 : `-fcf-protection=full` (Intel CET : IBT + Shadow Stack).
  - AArch64 : `-mbranch-protection=standard` (Pointer Authentication + Branch Target Identification).
  - Clang avancé (avec `-flto`) : `-fsanitize=cfi` (CFI fin sur appels indirects) et `-fsanitize=shadow-call-stack` (AArch64/RISC-V).
- **Optimisations défensives (à évaluer selon la cible)** :
  - `-fno-delete-null-pointer-checks` et `-fno-strict-overflow` : empêchent le compilateur d'éliminer des vérifications défensives à cause d'UB supposée.
  - `-fno-strict-aliasing` : recommandé par OpenSSF pour le code legacy ; sur du code C23 neuf et strictement testé par `TypeSanitizer`/`UBSan`, rester vigilant sur le compromis performance vs tolérance au punning de pointeurs.
- **Option parapluie GCC 14+** : `-fhardened` active un bouquet cohérent de protections en un seul flag (utile comme filet, mais les flags explicites restent préférables pour garantir la parité GCC/Clang).
- **Éditeur de liens (ELF Linux)** :
  - `-fPIE -pie` (exécutables) ou `-fPIC` (bibliothèques partagées) pour l'ASLR complet.
  - `-Wl,-z,relro -Wl,-z,now` (Full RELRO : table GOT en lecture seule dès le chargement).
  - `-Wl,-z,noexecstack` (pile non exécutable NX/DEP).
  - `-Wl,-z,nodlopen` (exécutables uniquement, empêche le chargement via `dlopen`).
  - `-Wl,--as-needed -Wl,--no-copy-dt-needed-entries` (réduit la surface de bibliothèques liées).

#### Vérification binaire post-compilation

- **`checksec`** (`pkgs.checksec`) : Inspecte les binaires ELF produits et vérifie RELRO, Stack Canary, NX, PIE, Fortify, RPATH/RUNPATH et symboles. L'option `--format=json --file=<bin>` permet une validation automatisée par OPA/Conftest ou `jq`.
- **`checksec.rs`** : Réécriture moderne en Rust multi-formats (ELF, PE, Mach-O), très rapide, mais **absente de Nixpkgs** sous cet attribut direct.
- **`hardening-check`** : Script Debian (`devscripts`) utile dans les pipelines Debian/Ubuntu, mais **absent de Nixpkgs**. `template-c` retient donc **`pkgs.checksec`** + politique Rego.

#### SAST (Semgrep vs CodeQL)

- **`Semgrep` (`pkgs.semgrep`)** :
  - **Atouts** : Exécution rapide sans compilation, règles YAML simples à écrire, export SARIF natif. Excellent pour bloquer les **API C interdites** (`gets`, `strcpy`, `strcat`, `sprintf`, `vsprintf`, `strtok`, `atoi`, `rand`, `system`, `mktemp`, `tmpnam`) et imposer des conventions internes.
  - **Limites critiques en C** : La version OSS ne résout ni les macros préprocesseur complexes, ni l'arithmétique de pointeurs, ni le flux de données inter-fichiers (inter-TU). En C, Semgrep est un **garde-fou syntaxique**, jamais un remplaçant de `clang-tidy`, `-fanalyzer` ou `CodeQL`.
- **`CodeQL` (GitHub)** :
  - **Atouts** : Compile le projet pour construire une base sémantique complète (avec macros résolues et types exacts), puis exécute une analyse de flux de contamination (*taint analysis*) interprocédurale profonde. Sortie SARIF native.
  - **Licence** : Gratuit pour les dépôts publics open-source ; commercial (GitHub Advanced Security) pour les dépôts privés. À intégrer comme workflow CI optionnel (GitHub Actions), hors boucle locale Nix.

#### Policy-as-Code, Secrets et Supply Chain (EU CRA)

- **`OPA / Conftest` (`pkgs.conftest`)** : Valide en Rego les fichiers structurés du projet :
  1. Présence obligatoire des flags de durcissement dans `CMakePresets.json`.
  2. Conformité du rapport JSON de `checksec` sur le binaire release (`full_relro`, `canary`, `nx`, `pie`, `fortify_source`).
  3. Conformité du SBOM CycloneDX (licences autorisées, absence de composants bannis).
- **`betterleaks` (`pkgs.betterleaks`)** : Successeur moderne de `gitleaks` (par le même auteur, Zachary Rice), plus rapide et plus précis sur la validation des tokens, avec sortie SARIF. Utilisé en pre-commit (`lefthook`) et dans la porte `--security`.
- **`syft` (`pkgs.syft`) et `Trivy` (`pkgs.trivy`)** :
  - `syft` génère un **SBOM CycloneDX JSON** à partir de l'arborescence, de l'image conteneur ou de la fermeture Nix (complété au besoin par `sbomnix` pour capturer exactement les bibliothèques C issues de `flake.lock`).
  - `trivy` scanne le dépôt, le SBOM CycloneDX et les images conteneurs pour détecter les CVE (avec sortie SARIF et blocage sur `HIGH,CRITICAL`).

---

### Catégorie 5 — Analyse dynamique, Sanitizers, Tests unitaires, Mocking et Couverture

#### Sanitizers compilateur : couverture et matrice d'incompatibilités

Les sanitizers instrumentent le binaire à la compilation avec un surcoût modéré (1,25× à 4×) et constituent le filet le plus rentable contre les bugs mémoire en C.

- **ASan (`-fsanitize=address`)** : Débordements tas/pile/globales, use-after-free, use-after-return (`ASAN_OPTIONS=detect_stack_use_after_return=1:strict_string_checks=1`), double-free.
- **LSan (`-fsanitize=leak`)** : Fuites mémoire tas. Actif par défaut avec ASan sur Linux x86_64/AArch64.
- **UBSan (`-fsanitize=undefined,integer,nullability` + `-fno-sanitize-recover=all`)** : Overflows d'entiers signés, décalages invalides, pointeurs nuls, désalignements, accès hors bornes statiques. Clang 20+ enrichit les raisons d'arrêt (*trap reasons*) pour faciliter le diagnostic.
- **TSan (`-fsanitize=thread`)** : Courses aux données (*data races*) et interblocages (*deadlocks*) dans les programmes multi-threads.
- **MSan (`-fsanitize=memory`)** : Lectures de mémoire non initialisée (Clang uniquement, Linux). **Contrainte lourde** : toutes les bibliothèques liées (y compris la libc/dépendances tierces) doivent être instrumentées MSan, sinon de faux positifs apparaissent immédiatement.
- **Nouveaux sanitizers (2025–2026)** :
  - **HWASan (`-fsanitize=hwaddress`)** : Variante basse empreinte mémoire sur ARM64 (Top-Byte Ignore).
  - **RealtimeSanitizer (`-fsanitize=realtime`, Clang 20+)** : Détecte les appels non déterministes (`malloc`, `free`, `pthread_mutex_lock`, appels système bloquants) dans les fonctions annotées `[[clang::nonblocking]]`. Très pertinent pour les templates enfants audio/temps réel/embarqué.
  - **TypeSanitizer (`-fsanitize=type`, Clang 20+)** : Détecte les violations d'aliasing strict (TBAA) via une mémoire fantôme dédiée.

**Matrice stricte de compatibilité des sanitizers** :

| Combinaison | Compatible ? | Règle d'exécution dans `template-c` |
| :--- | :---: | :--- |
| **ASan + LSan + UBSan** | **Oui** | Preset standard `clang-asan-ubsan` (exécuté à chaque `--sanitizers`). |
| **TSan + UBSan** | **Oui** (avec précaution) | Preset isolé `clang-tsan` (si le projet utilise des threads). |
| **TSan + ASan / MSan / LSan** | **Non** | Mémoires fantômes incompatibles — builds séparés obligatoires. |
| **MSan + ASan / TSan** | **Non** | Build isolé + dépendances instrumentées requises. |
| **TySan + ASan / TSan / UBSan** | **Non** | Build isolé dédié aux audits TBAA. |
| **Sanitizers + Valgrind** | **Non (jamais)** | Conflit d'interception mémoire — lancer Valgrind uniquement sur un binaire Debug non instrumenté. |
| **Sanitizers + Nix `fortify`** | **Conflit fréquent** | Désactiver `fortify` dans le `devShell` (`hardeningDisable`). |

#### `Valgrind` (3.24 – 3.26, `pkgs.valgrind`, passé en GPLv3 à partir de 3.26.0)

- **Memcheck** reste irremplaçable malgré ASan/MSan : il détecte les **lectures de mémoire non initialisée** sans avoir à recompiler la glibc ni les bibliothèques tierces (contournant la limite pratique de MSan).
- **Helgrind** et **DRD** détectent les erreurs de synchronisation POSIX (`pthread`), avec un surcoût supérieur à TSan (20× à 50×) mais sans recompilation.
- **Place dans `template-c`** : Exécuté sur le preset `gcc-debug` (non sanitisé) en CI ou via `--valgrind` : `valgrind --error-exitcode=1 --leak-check=full --show-leak-kinds=all --track-origins=yes`.

#### Frameworks de tests unitaires et stratégies de mocking

| Critère | **CMocka** | **Unity** (+ CMock/Ceedling) | **Check** | **Criterion** | **Munit** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Isolation crash (fork)** | Non (sauf CTest par binaire) | Non | **Oui** (`fork()` par test) | **Oui** (natif + timeouts) | Optionnel (`fork`) |
| **Mocking natif** | **Oui** (`will_return`, `expect_*` + `-Wl,--wrap`) | Via **CMock** (générateur Ruby) | Non (coupler à FFF) | Non (coupler à FFF) | Non |
| **Détection fuites intégrée** | **Oui** (`test_malloc`/`test_free`) | Non | Non | Non | Non |
| **Portabilité bare-metal** | Moyenne (libc minimale) | **Excellente** (C pur, sans `malloc`) | Faible (POSIX `fork`) | Faible (POSIX + extensions) | Bonne |
| **Boilerplate** | Moyen | Moyen | Élevé | **Très faible** (auto-register) | Faible |
| **Sortie CI (JUnit/TAP)** | JUnit XML, TAP, Subunit | TAP (via plugins/scripts) | XML, TAP | JSON, XML, TAP | TAP |
| **Nixpkgs** | `pkgs.cmocka` | `pkgs.unity-test` | `pkgs.check` | `pkgs.criterion` | Absent (vendoring 2 fichiers) |
| **Verdict `template-c`** | **Défaut recommandé (systèmes/CLI/libs)** | **Option enfant (`template-embedded-c`)** | Alternative POSIX | Alternative zéro-boilerplate | Prototypes légers |

**Stratégies de mocking en C** :
1. **Wrapping éditeur de liens (`-Wl,--wrap=symbol`) avec CMocka** : Intercepte n'importe quelle fonction C ou syscall (`open`, `read`, `malloc`) au lien des tests, sans polluer le code de production avec des `#ifdef TESTING`.
2. **Injection de dépendances par table de pointeurs de fonctions (`struct ops`)** : Recommandée pour les interfaces I/O, réseau ou stockage des bibliothèques C propres.
3. **Fake Function Framework (`FFF`)** : Un seul header (`fff.h`), idéal en complément de `Unity` ou `Criterion`.

#### Couverture de code et MC/DC

- **Écosystème GCC : `gcov` + `gcovr` 8+ (`pkgs.gcovr`)** :
  - Flags de compilation : `--coverage -O0 -g` + **`-fcondition-coverage`** (GCC 14+ pour MC/DC).
  - Seuils bloquants natifs en CI :
    `gcovr --root . --filter 'src/' --txt-metric branch --fail-under-line 90 --fail-under-branch 80 --fail-under-condition 75 --cobertura build/coverage.xml`
  - Supporte également `lcov` (`pkgs.lcov`) pour les visualisations HTML classiques, mais `gcovr` est plus simple et plus strict pour les portes CI.
- **Écosystème Clang : `llvm-profdata` + `llvm-cov` (`pkgs.llvmPackages.llvm`)** :
  - Flags : `-fprofile-instr-generate -fcoverage-mapping -fcoverage-mcdc` (Clang 18+ pour MC/DC).
  - Couverture basée sur l'AST source (plus précise que `gcov` face aux macros multi-lignes et expressions ternaires).
  - Export JSON/LCOV et rapports `--show-mcdc`.
- **Verdict pour `template-c`** : Utiliser **`gcovr` 8+** sur le preset `gcc-coverage` comme porte universelle (seuils `--fail-under-line` et `--fail-under-branch` natifs), tout en exposant un preset optionnel `clang-coverage` (`llvm-cov`) pour les projets strictement LLVM.

---

### Catégorie 6 — Fuzzing, Property-Based Testing (PBT), Mutation Testing et Chaos

#### Fuzzing guidé par couverture

- **`libFuzzer` (intégré à Clang : `-fsanitize=fuzzer,address,undefined`)** :
  - *Statut 2025–2026* : LLVM maintient `libFuzzer` en mode maintenance (*maintenance-only*), mais l'interface standard `int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)` reste le **contrat universel de l'industrie**.
  - *Rôle dans `template-c`* : Idéal pour la **porte `--fuzz` rapide** (exécution en processus unique, zéro configuration externe, smoke test de 15 à 30 secondes + rejeu déterministe du corpus de régression `fuzz/corpus/`).
- **`AFL++` (4.x, `pkgs.aflplusplus`)** :
  - Moteur open-source SOTA pour les campagnes approfondies (CI nocturne ou dédiée). Apporte le mode persistant, **CMPLOG**, **LAF-INTEL** (découpage des comparaisons multi-octets), minimisation de corpus (`afl-cmin`, `afl-tmin`) et mode binaire QEMU/Frida.
  - **Compatibilité directe** : Un harnais écrit pour `LLVMFuzzerTestOneInput` se compile directement avec `afl-clang-fast -fsanitize=fuzzer` sans réécriture.
- **`Honggfuzz` (`pkgs.honggfuzz`)** : Complément pertinent pour les cibles multi-threads et le traçage matériel (Intel PT/BTS).
- **`OSS-Fuzz` / `ClusterFuzzLite`** : `ClusterFuzzLite` permet d'exécuter du fuzzing différentiel par Pull Request et du fuzzing batch dans GitHub Actions / GitLab CI avec persistance de corpus.

#### Property-Based Testing (PBT)

- **`theft`** (QuickCheck pour C, avec génération aléatoire déterministe et *shrinking* automatique des contre-exemples) : Très utile pour tester des invariants d'encodeurs/décodeurs ou de structures de données. **Absent de Nixpkgs** (à intégrer en dépendance optionnelle ou vendoring contrôlé).
- **`DeepState`** (Trail of Bits) : Permet d'écrire des tests paramétrés unifiés exécutables par `libFuzzer`, `AFL++`, `Honggfuzz` ou l'exécution symbolique (`angr`/`KLEE`). Plus orienté C++ en pratique (macros GoogleTest-like).

#### Mutation Testing

Le mutation testing vérifie que les tests unitaires détectent réellement les régressions (et ne se contentent pas d'exécuter des lignes sans assertions).

- **`Mull`** : Outil SOTA pour C/C++ basé sur un plugin compilateur LLVM IR (`mull-ir-frontend`). Supporte activement **LLVM 16 jusqu'à LLVM 23**, injecte les mutants dans un seul binaire et les évalue rapidement par sous-processus. **Limite opérationnelle** : **Absent de Nixpkgs amont** (nécessite une dérivation Nix dédiée ou un conteneur CI).
- **`Dredd`** (recherche/open-source récent) : Mutation au niveau source scalable pour grandes bases C/C++.
- **`dextool mutate`** : Mutation basée sur l'AST Clang (écrit en D, installation lourde, absent de Nixpkgs).
- **`universalmutator`** (Trail of Bits) : Approche par expressions régulières en Python ; moins précise mais simple à déployer ponctuellement.
- **Verdict pour `template-c`** : Non inclus dans le chemin critique local par défaut (absence Nixpkgs), documenté comme porte CI nocturne optionnelle (conteneur `Mull` ou overlay Nix dédié).

#### Injection de fautes et Chaos

- **`libfiu`** (injection dynamique de pannes sur syscalls POSIX et points personnalisés) et **`failmalloc`** (simulation de `malloc` retournant `NULL`) : Utiles pour tester la robustesse OOM/I/O, mais **absents de Nixpkgs amont**.
- **Alternative 100 % Nix-native recommandée dans `template-c`** : Utiliser **`-Wl,--wrap=malloc,calloc,realloc`** avec **`CMocka`** pour simuler de manière déterministe des échecs d'allocation à la *N*-ième requête sur chaque fonction publique (vérification stricte d'absence de fuite et d'état cohérent en cas d'OOM).

---

### Catégorie 7 — Vérification formelle, contrats, exécution symbolique et recherche (2022–2026)

#### Outils de vérification formelle open-source

1. **`Frama-C` (versions 32 Germanium à 34 Selenium en 2025–2026, `pkgs.frama-c`)** :
   - Développé par CEA-List et Inria ; référence industrielle et académique dédiée exclusivement au C.
   - **Plugin `Eva`** (interprétation abstraite) : Prouve l'absence d'erreurs runtime (débordements de tableaux, divisions par zéro, dépassements d'entiers, pointeurs invalides) sans écrire de contrats complets.
   - **Plugin `WP`** (vérification déductive) : Prouve la conformité du code C à des spécifications formelles en **ACSL** (*ANSI/ISO C Specification Language*) via les solveurs SMT (`Alt-Ergo`, `Z3`, `CVC5`).
   - Les versions 32–34 améliorent le parsing C23 et les prédicats ACSL.
2. **`CBMC` (v6.x, `pkgs.cbmc`)** :
   - *Bounded Model Checker* précis au bit près (utilisé en production sur AWS `s2n-tls`, FreeRTOS et le noyau Linux).
   - Vérifie automatiquement les bornes mémoire, pointeurs, overflows et assertions (`__CPROVER_assert`, `__CPROVER_assume`) sur des fonctions critiques (parseurs binaires, logique cryptographique, machines à états) sans nécessiter un écosystème lourd.
   - **Verdict** : **Meilleur point d'entrée formel** pour la porte optionnelle `--formal` de `template-c` (disponible dans Nixpkgs, courbe d'apprentissage raisonnable).
3. **`ESBMC`** :
   - Model checker SMT supportant le C multi-thread et l'analyse de flottants, avec travaux récents *ESBMC-AI* combinant LLM et génération d'invariants. **Absent de Nixpkgs**.
4. **`KLEE` (`pkgs.klee`) et `SeaHorn`** :
   - `KLEE` (exécution symbolique sur LLVM IR) génère automatiquement des cas de tests atteignant des chemins profonds et détecte les bugs mémoire ; sensible à l'explosion combinatoire sur les boucles complexes.
   - `SeaHorn` (vérification LLVM par *Constrained Horn Clauses*) reste surtout un outil de recherche et de vérification spécialisée (**absent de Nixpkgs**).

#### Sûreté mémoire pour le C : recherche et compilateurs 2024–2026

| Initiative | Approche technique | Statut 2025–2026 | Impact pour `template-c` |
| :--- | :--- | :--- | :--- |
| **Clang `-fbounds-safety`** (Apple / LLVM) | Extension C avec annotations de bornes (`__counted_by`, `__sized_by`, `__single`), vérification compilateur + élimination redondante (`ConstraintElimination`), compatible ABI C. | En cours d'intégration amont dans LLVM 20–22 ; convergence forte avec `counted_by` de GCC 15/16. | **Trajectoire prioritaire** : adopter dès maintenant une macro portable `COUNTED_BY(n)` sur les FAM. |
| **`Fil-C`** (Filip Pizlo) | Fork Clang 20 avec capacités invisibles (*InvisiCaps*) et ramasse-miettes concurrent précis sur matériel standard (x86_64/ARM64). | Projet open-source très actif ; compile OpenSSH, CPython, LibreOffice quasi sans modification ; surcoût CPU/RAM notable. | À surveiller comme **cible de test/sandboxing haute sécurité**, inadapté au bare-metal/temps réel strict. |
| **`TrapC`** (Robin Rowe) | Proposition ISO WG14 N3423 (fév. 2025) : supprime UB, `goto`, `union` ; ajoute `trap`, `alias` et pointeurs sûrs (*MSP*) sans GC. | Phase précoce d'implémentation compilateur ; dialecte non standard. | Veille uniquement — ne pas coupler `template-c`. |
| **`Checked C` / `3C`** | Pointeurs vérifiés (`_Ptr`, `_Array_ptr`) + outil de migration automatique `3C`. | Spécification v1.0 stabilisée, mais dynamique communautaire éclipsée par `-fbounds-safety` dans LLVM amont. | Veille uniquement. |

#### Normes de codage (MISRA C & SEI CERT C)

- **MISRA C:2023 et MISRA C:2025** : MISRA C:2023 intègre les spécificités C11/C17 (atomiques, threads). **MISRA C:2025** affine les règles (ex. *Rule 8.18* sur les définitions tentatives dans les headers) et prépare l'évolution moderne du C. Applicable prioritairement dans le template enfant `template-embedded-c` (automobile ISO 26262, médical IEC 62304, avionique DO-178C).
- **SEI CERT C** : Centré sur la sécurité (prévention des CVE/CWE). Directement exploitable dès `template-c` via les vérificateurs `cert-*` de `clang-tidy` et l'analyseur `cppcheck`.

---

### Catégorie 8 — Harness Engineering pour agents IA & Architecture héritable (`template-c` -> `template-<techno>-c`)

#### Pourquoi le C exige un harness déterministe face aux agents IA

Les évaluations 2025–2026 (`CyberSecEval 4`, `SecVulEval`, `CWEval`, `LLM-CSEC`) mettent en évidence quatre faiblesses structurelles des agents IA en C :
1. **Taux élevé de vulnérabilités mémoire** (12 % à 65 % selon les tâches) : appels `strcpy`/`sprintf`, absence de vérification de `malloc`, overflows d'entiers lors du calcul `count * sizeof(T)`.
2. **Cécité interprocédurale** (*context starvation*) : sur `SecVulEval`, même les meilleurs modèles plafonnent autour de ~24 % F1 en localisation fine de vulnérabilités dans de vrais projets C multi-fichiers.
3. **Contournement du système de build** : sans garde-fou explicite, un agent lance `gcc src/foo.c` à la main, ignore `CMakePresets.json`, laisse `compile_commands.json` obsolète et masque les erreurs de flags stricts.
4. **Inflation de contexte** : des sorties verbeuses de CMake, `clang-tidy` ou `valgrind` saturent la fenêtre de contexte de l'agent. Toutes les portes doivent appliquer le principe **silencieux en cas de succès, diagnostic compact et actionnable en cas d'échec**.

#### Portes de vérification en couches (alignées sur `template-base`)

Chaque porte s'exécute via `scripts/verify.sh <flag>` (qui délègue aux modules `scripts/verify.d/`). En cas de succès, la sortie reste vide ou réduite à une ligne de statut ; en cas d'échec, le script affiche le chemin exact du fichier, la ligne, le nom de la règle et la commande de reproduction.

| Porte (`verify.sh`) | Outils exécutés | Preset CMake utilisé | Latence cible | Hook `lefthook` | Bloquant CI |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `--format` | `treefmt --fail-on-change` (`clang-format`, `gersemi`) | Aucun | < 2 s | `pre-commit` | Oui |
| `--lint` | Build Clang `-Werror`, `clang-tidy`, `cppcheck`, `lizard` | `clang-dev` | 5–20 s | `pre-push` (incrémental) | Oui |
| `--unit` | `ctest --output-on-failure` (CMocka) + `gcovr` (seuils ligne/branche) | `gcc-coverage` | 5–20 s | `pre-push` | Oui |
| `--sanitizers` | Build + `ctest` sous **ASan + UBSan + LSan** (+ `clang-tsan` si threads) | `clang-asan-ubsan` | 10–30 s | Manuel / agent avant fin de tâche | Oui |
| `--security` | GCC `-fanalyzer` + Build `gcc-release-hardened` + `checksec --format=json` + `conftest` + `semgrep` + `betterleaks` + `syft`/`trivy` | `gcc-analyzer` & `gcc-release-hardened` | 20–60 s | `betterleaks` en `pre-commit`, reste en CI | Oui |
| `--fuzz` | Rejeu du corpus + smoke fuzzing `libFuzzer` (`-max_total_time=15`) | `clang-fuzz` | 15–45 s | CI PR | Oui (si `enable_fuzzing`) |
| `--abi` | `abidw` + `abidiff` contre la référence `.abi` versionnée | `gcc-debug` | 2–5 s | CI PR | Oui (si `project_type == library`) |
| `--valgrind` | `valgrind --leak-check=full --track-origins=yes` sur `ctest` | `gcc-debug` | 30–120 s | CI nocturne / opt-in | Recommandé |
| `--formal` | `cbmc` (ou `frama-c -eva`) sur les cibles critiques déclarées | Dédié | 1–10 min | CI nocturne / opt-in | Opt-in |
| `--all` | Enchaîne `--format`, `--lint`, `--unit`, `--sanitizers`, `--security`, `--fuzz` (si actif), `--abi` (si library) | Multi-presets | 1–3 min | Gate finale agent & CI | Oui |

#### Règles `.agents/stack-c.md` contre les pièges LLM récurrents

Le fichier `.agents/stack-c.md` (chargé automatiquement par `AGENTS.md`) doit énoncer des interdits vérifiables et des patrons obligatoires :
1. **Builds exclusivement via Presets** : Toujours utiliser `cmake --preset <nom>` et `cmake --build --preset <nom>` ; ne jamais appeler `gcc`/`clang` directement.
2. **Fonctions bannies (vérifiées par Semgrep + `clang-tidy`)** : `gets`, `strcpy`, `strcat`, `sprintf`, `vsprintf`, `scanf("%s")`, `strncpy` (piège de non-terminaison `\0`), `strtok`, `atoi`/`atol`/`atof`, `rand`/`srand`, `system`, `mktemp`, `tmpnam`.
3. **Arithmétique sûre et bornes** : Utiliser `size_t` pour les tailles et index ; ne jamais décrémenter un `size_t` avec `i >= 0` ; utiliser `<stdckdint.h>` (`ckd_mul`, `ckd_add`) en C23 (ou `__builtin_mul_overflow`) avant toute allocation dynamique ; annoter les tableaux flexibles avec `COUNTED_BY(field)`.
4. **Zéro VLA et zéro mémoire non initialisée** : Interdiction des tableaux à longueur variable (`-Wvla`) ; initialisation systématique (`= {0}` ou `= {}` en C23) ; préférer `calloc` à `malloc` lorsque le coût est négligeable.
5. **Gestion déterministe des ressources** : Patron unique de sortie `goto cleanup;` pour libérer mémoire, descripteurs et verrous ; mise à `nullptr` après `free` si le pointeur reste dans la portée ; documentation explicite de la propriété (*ownership*) dans chaque header.
6. **Visibilité des symboles (`project_type == library`)** : Tout symbole interne doit être `static` ; compilation avec `-fvisibility=hidden` et macro d'export explicite (`MYLIB_API`) uniquement sur l'API publique dans `include/<pkg>/`.
7. **Boucle agent obligatoire** : Après toute modification `.c`/`.h`, l'agent lance `./scripts/verify.sh --format --lint --sanitizers` avant de passer à la suite, puis `./scripts/verify.sh --all` avant de conclure.

#### Mécanismes d'héritabilité (`template-base` -> `template-c` -> `template-<techno>-c`)

L'héritabilité via Copier doit éviter les conflits de fusion lors de `copier update`. `template-c` sépare strictement **fichiers gérés par le parent** et **points d'extension enfants** :

1. **Nix (`flake-parts`) — `nix/parts/c.nix`** :
   - Expose des options extensibles (`cToolchain.extraPackages`, `cToolchain.hardeningDisable`, `cToolchain.compilerPackages`) plutôt qu'un `flake.nix` monolithique.
   - `template-embedded-c` ajoute `nix/parts/embedded-c.nix` (`gcc-arm-embedded`, `openocd`, `probe-rs`, `unity-test`) et règle `hardeningDisable = [ "all" ]` pour la cross-compilation bare-metal.
   - `template-ebpf-c` ajoute `nix/parts/ebpf-c.nix` (`libbpf`, `bpftool`, `llvmPackages.clang-unwrapped` pour `-target bpf`).
2. **CMake modulaire — `cmake/` et `CMakePresets.json` v10** :
   - `CMakePresets.json` racine importe deux fichiers via `"include"` : `cmake/presets/c-base.json` (géré par `template-c`) et `cmake/presets/local.json` (géré par le template enfant ou le projet).
   - Les modules `cmake/CompilerWarnings.cmake`, `cmake/Hardening.cmake`, `cmake/Sanitizers.cmake`, `cmake/Coverage.cmake` définissent des cibles `INTERFACE` (`project_warnings`, `project_hardening`, `project_sanitizers`). Un template enfant surcharge ou complète ces cibles sans réécrire `CMakeLists.txt`.
3. **Portes modulaires — `scripts/verify.d/`** :
   - Le routeur `scripts/verify.sh` (hérité de `template-base`) découvre dynamiquement les scripts numérotés dans `scripts/verify.d/` :
     - `10-c-format.sh`, `20-c-lint.sh`, `30-c-unit.sh`, `40-c-sanitizers.sh`, `50-c-security.sh`, `60-c-fuzz.sh`, `70-c-abi.sh`.
   - Un template enfant insère `55-embedded-size.sh` (vérification budget Flash/RAM via `arm-none-eabi-size`) ou `55-ebpf-verifier.sh` (test de chargement BPF) sans modifier les scripts parents.
4. **Policy-as-Code — `policy/`** :
   - Chaque couche ajoute ses propres fichiers `.rego` dans `policy/` (`c_presets.rego`, `c_hardening.rego`, puis `embedded_memory.rego` ou `ebpf_caps.rego`), évalués ensemble par `conftest test`.
5. **Paramétrage Copier (`copier.yml`)** :
   - `project_type`: `executable` | `library` (active l'arborescence `include/<pkg>/`, le fichier `<pkg>.pc.in`, `-fvisibility=hidden`, la porte `--abi` via `libabigail`, et les cibles CMake `install`/`export`).
   - `c_standard`: `23` (défaut) | `17` | `11`.
   - `test_framework`: `cmocka` (défaut) | `unity`.
   - `enable_threads`: `bool` (active le preset `clang-tsan` dans `--sanitizers`).
   - `enable_fuzzing`: `bool` (génère `fuzz/`, corpus initial et porte `--fuzz`).
   - `enable_formal`: `bool` (génère `formal/` avec harnais `cbmc` et porte `--formal`).

---

## 3. Matrice comparative synthétique

> **Légende Nixpkgs** : Attribut vérifié sur Nixpkgs amont (`pkgs.<attr>`), ou `❌ Absent` si indisponible en paquet top-level standard (nécessite overlay Nix, vendoring ou conteneur).

| Outil | Catégorie | Maturité | Auto-fix | SARIF | Nixpkgs | Coût / Licence | Verdict `template-c` |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **CMake (3.31/4.0) + Ninja** | 1 — Build | Production | Non | Non | `cmake`, `ninja` | Gratuit / BSD-3, Apache-2.0 | **Cœur obligatoire** |
| **Meson (1.7/1.8)** | 1 — Build | Production | Non | Non | `meson` | Gratuit / Apache-2.0 | Alternative hors-template |
| **`pkgconf`** | 1 — Dépendances | Production | Non | Non | `pkgconf` | Gratuit / ISC | **Cœur obligatoire** |
| **`clang-format`** | 1 — Formatage | Production | **Oui** | Non | `clang-tools` | Gratuit / Apache-2.0 | **Cœur obligatoire** (via `treefmt`) |
| **`gersemi`** | 1 — Formatage CMake | Production | **Oui** | Non | `gersemi` | Gratuit / MPL-2.0 | **Cœur obligatoire** (via `treefmt`) |
| **`cmake-format`** | 1 — Formatage CMake | Déclinant | Oui | Non | `cmake-format` | Gratuit / GPL-3.0 | Remplacé par `gersemi` |
| **`treefmt-nix`** | 1 — Orchestration fmt | Production | **Oui** | Non | Flake (`treefmt-nix`) | Gratuit / MIT | **Cœur obligatoire** |
| **`ccache` / `mold`** | 1 — Accélération | Production | Non | Non | `ccache`, `mold` | Gratuit / GPL-3.0, MIT | Optionnels (devShell) |
| **Clang (20/21/22)** | 2 — Compilateur | Production | Non | Natif (`-fdiagnostics-format`) | `llvmPackages_20/21.clang` | Gratuit / Apache-2.0 | **Cœur obligatoire** (dev/lint/fuzz) |
| **GCC (15/16)** | 2 — Compilateur | Production | Non | Natif (`-fdiagnostics-add-output`) | `gcc15` / `gcc` | Gratuit / GPL-3.0 | **Cœur obligatoire** (analyzer/release) |
| **`clang-tidy`** | 2 — Linter sémantique | Production | Partiel (`--fix`) | Natif (LLVM 20+) / `CodeChecker` | `clang-tools` | Gratuit / Apache-2.0 | **Cœur obligatoire** (`--lint`) |
| **`include-what-you-use`** | 2 — Hygiène headers | Mature (couplé Clang) | Oui (`fix_includes`) | Non | `include-what-you-use` | Gratuit / NCSA | Optionnel (`--iwyu`, libs) |
| **`cppcheck` (2.16–2.19)** | 3 — Analyse statique | Production | Non | **Natif** (2.16+) | `cppcheck` | Gratuit / GPL-3.0 (Premium payant) | **Cœur obligatoire** (`--lint`) |
| **GCC `-fanalyzer`** | 3 — Analyse statique | Production (C) | Non | **Natif** (GCC 15+) | `gcc` | Gratuit / GPL-3.0 | **Cœur obligatoire** (`--security`) |
| **`CodeChecker` (6.25+)** | 3 — Agrégateur CSA | Production | Non | **Natif** | `codechecker` | Gratuit / Apache-2.0 | Recommandé (CI SARIF unifié) |
| **Meta `Infer`** | 3 — Analyse statique | Production (lourd) | Non | Via convertisseur | `infer` | Gratuit / MIT | Optionnel CI avancée |
| **`flawfinder`** | 3 — Scanner lexical | Mature (limité) | Non | **Natif** | `flawfinder` | Gratuit / GPL-2.0 | Secondaire (redondant avec Semgrep) |
| **`splint`** | 3 — Analyse statique | **Obsolète** | Non | Non | `splint` | Gratuit / GPL-2.0 | **À bannir** (incomp. C11/C23) |
| **`lizard`** | 3 — Complexité | Production | Non | Non | `python3Packages.lizard` | Gratuit / MIT | **Cœur obligatoire** (`--lint`) |
| **`libabigail` (`abidiff`)** | 3 — Stabilité ABI | Production | Non | Non | `libabigail` | Gratuit / Apache-2.0 | **Obligatoire si `library`** (`--abi`) |
| **PVS-Studio / Coverity** | 3 — SAST commercial | Entreprise | Non | **Natif** | ❌ Absent (propriétaire) | Commercial (gratuit OSS) | Hors socle (option entreprise) |
| **Polyspace / Astrée** | 3/7 — Formel commercial | Entreprise critique | Non | **Natif** | ❌ Absent (propriétaire) | Commercial | Hors socle (`embedded` certifié) |
| **`checksec`** | 4 — Audit binaire | Production | Non | Non (JSON -> OPA) | `checksec` | Gratuit / BSD-3 | **Cœur obligatoire** (`--security`) |
| **`checksec.rs` / `hardening-check`** | 4 — Audit binaire | Production | Non | Non (JSON) | ❌ Absent | Gratuit / BSD / GPL | Remplacés par `pkgs.checksec` |
| **`Semgrep`** | 4 — SAST règles | Production (limité en C) | Partiel | **Natif** | `semgrep` | Gratuit (LGPL) / Pro | **Obligatoire** (API bannies C) |
| **`CodeQL`** | 4 — SAST profond | Production | Non | **Natif** | ❌ Absent (CLI GitHub) | Gratuit OSS / GHAS | Workflow CI optionnel |
| **`OPA / Conftest`** | 4 — Policy-as-Code | Production | Non | Via plugin | `conftest` | Gratuit / Apache-2.0 | **Cœur obligatoire** (`--security`) |
| **`betterleaks`** | 4 — Secrets | Production | Non | **Natif** | `betterleaks` | Gratuit / MIT | **Cœur obligatoire** (pre-commit/CI) |
| **`syft` + `Trivy`** | 4 — SBOM & CVE | Production | Non | **Natif** (Trivy) | `syft`, `trivy` | Gratuit / Apache-2.0 | **Cœur obligatoire** (`--security`) |
| **ASan / UBSan / LSan / TSan** | 5 — Sanitizers | Production | Non | Non | Intégré Clang/GCC | Gratuit / Apache-2.0, GPL | **Cœur obligatoire** (`--sanitizers`) |
| **MSan / RTSan / TySan** | 5 — Sanitizers avancés | Production (ciblé) | Non | Non | Intégré Clang 20+ | Gratuit / Apache-2.0 | Spécialisés (RT/TBAA/MSan rebuild) |
| **`Valgrind` (3.24–3.26)** | 5 — Dynamique | Production | Non | Non (XML) | `valgrind` | Gratuit / GPL-3.0 (3.26+) | Recommandé (`--valgrind`, CI) |
| **`CMocka`** | 5 — Tests & Mocking | Production | Non | Non (JUnit/TAP) | `cmocka` | Gratuit / Apache-2.0 | **Défaut obligatoire** (`--unit`) |
| **`Unity`** | 5 — Tests embarqués | Production | Non | Non (TAP) | `unity-test` | Gratuit / MIT | Option `template-embedded-c` |
| **`Check` / `Criterion`** | 5 — Tests isolés | Production | Non | Non (XML/JSON) | `check`, `criterion` | Gratuit / LGPL / MIT | Alternatives POSIX |
| **`gcovr` (8+) / `llvm-cov`** | 5 — Couverture & MC/DC | Production | Non | Non (Cobertura/JSON) | `gcovr`, `llvmPackages.llvm` | Gratuit / BSD / Apache-2.0 | **Cœur obligatoire** (`--unit`) |
| **`libFuzzer`** | 6 — Fuzzing CI | Maintenance (interface std) | Non | Non | Intégré Clang | Gratuit / Apache-2.0 | **Cœur si `enable_fuzzing`** (`--fuzz`) |
| **`AFL++` (4.x)** | 6 — Fuzzing profond | Production | Non | Non | `aflplusplus` | Gratuit / Apache-2.0 | Recommandé (campagnes CI longues) |
| **`Honggfuzz`** | 6 — Fuzzing matériel | Production | Non | Non | `honggfuzz` | Gratuit / Apache-2.0 | Optionnel (multi-thread / Intel PT) |
| **`Mull` (LLVM 16–23)** | 6 — Mutation testing | Mature | Non | Non | ❌ Absent | Gratuit / Apache-2.0 | Optionnel CI (conteneur/overlay) |
| **`theft` / `libfiu`** | 6 — PBT / Chaos | Niche / Stable | Non | Non | ❌ Absent | Gratuit / ISC / Public Domain | Optionnels (remplacé par `--wrap` OOM) |
| **`CBMC` (6.x)** | 7 — Model checking | Production | Non | Via JSON/SARIF | `cbmc` | Gratuit / BSD-4 | **Défaut si `enable_formal`** (`--formal`) |
| **`Frama-C` (32–34)** | 7 — Preuve formelle | Production (critique) | Non | Via plugin | `frama-c` | Gratuit / LGPL-2.1 | Recommandé (code critique / embarqué) |
| **`ESBMC` / `SeaHorn`** | 7 — Vérif. formelle | Recherche / Industriel | Non | Partiel | ❌ Absent | Gratuit / Apache-2.0, BSD | Veille / spécialisé |
| **`KLEE`** | 7 — Exécution symb. | Mature (recherche+) | Non | Non | `klee` | Gratuit / NCSA | Optionnel (génération de tests) |
| **`Fil-C` / `TrapC`** | 7 — C sûr mémoire | Expérimental / Actif | Non | Non | ❌ Absent | BSD/Apache (Fil-C) | Veille 2026 (non standard) |

---

## 4. Angles morts majeurs de l'écosystème C en 2026

Même avec un outillage SOTA complet, huit faiblesses structurelles subsistent en 2026 et doivent rester explicites dans la conception de `template-c` :

1. **Absence de lockfile et de gestionnaire de paquets canonique** : Contrairement à Cargo (`Cargo.lock`), uv (`uv.lock`) ou Go (`go.sum`), le C n'a pas de manifeste standard. Les bibliothèques vendored (copiées dans `third_party/`) échappent souvent à `syft` et `trivy`, créant un risque direct de non-conformité EU CRA. *Parade* : imposer les dépendances via `flake.lock` (Nix) et interdire le vendoring non déclaré dans un registre SBOM/Conftest.
2. **Opacité du préprocesseur et explosion combinatoire des `#ifdef`** : Un analyseur statique (`clang-tidy`, `cppcheck`, `-fanalyzer`, `CBMC`) ne vérifie que la branche prétraitée pour la configuration active. Du code mort ou vulnérable caché derrière `#ifdef TARGET_ARM` passe inaperçu sur un runner x86_64. *Parade* : minimiser les `#ifdef`, préférer l'injection de dépendances par fichiers d'implémentation séparés et tester une matrice de presets en CI.
3. **Schisme `compile_commands.json` entre GCC et Clang** : Les outils d'analyse moderne (LSP `clangd`, `clang-tidy`, IWYU) reposent sur Clang, tandis que le durcissement Linux/embarqué et `-fanalyzer` reposent souvent sur GCC. Tout mélange des flags dans une base de compilation unique casse le linting. *Parade* : isoler strictement les répertoires de build par compilateur (`build/clang-*` et `build/gcc-*`).
4. **Angle mort dynamique des lectures non initialisées** : ASan ne détecte pas les lectures mémoire non initialisées ; MSan exige de recompiler toute la chaîne de bibliothèques liées ; `-ftrivial-auto-var-init=zero` masque le bug logique en initialisant à zéro ; Valgrind Memcheck reste lent (20× à 50×) et incompatible avec ASan. *Parade* : combiner `-Wuninitialized`, GCC `-fanalyzer` et une passe `Valgrind` dédiée sur binaire Debug non instrumenté.
5. **Limite intrinsèque du durcissement binaire** : `_FORTIFY_SOURCE=3`, Full RELRO, PIE, CET/PAC et Stack Canaries compliquent fortement l'exploitation, mais ne prouvent pas l'absence de corruption mémoire. `-fbounds-safety` progresse dans LLVM amont mais reste encore partiellement déployé sur l'écosystème Linux complet ; `Fil-C` impose un ramasse-miettes et un surcoût incompatible avec l'embarqué strict.
6. **Coût combinatoire des analyses dynamiques mutuellement exclusives** : Impossible d'exécuter ASan, TSan, MSan, TySan, Valgrind et Coverage dans un même binaire. Une couverture dynamique complète impose 3 à 5 compilations distinctes en CI, d'où l'importance de `ccache`, `mold` et du découpage en portes (`--unit`, `--sanitizers`, `--valgrind`).
7. **Manques dans Nixpkgs amont pour les disciplines avancées** : Plusieurs outils modernes utiles en C (`mull`, `esbmc`, `libfiu`, `theft`, `checksec-rs`) ne disposent pas de paquets standards dans Nixpkgs amont. Les intégrer exige des dérivations personnalisées ou des images OCI dédiées en CI.
8. **Règles indécidables et faux sentiment de sécurité avec les agents IA** : Les linters vérifient les règles décidables (syntaxe, types locaux, API bannies), mais échouent sur les invariants protocolaires, les durées de vie complexes et les courses logiques. Sans tests unitaires ciblés, fuzzing (`LLVMFuzzerTestOneInput`) et vérification formelle (`CBMC`) sur les parseurs d'entrées non fiables, un agent IA peut satisfaire le compilateur tout en introduisant une faille exploitable.

---

## 5. Architecture de référence et snippets de configuration concrets

### Arborescence cible de `template-c` (superposée à `template-base`)

```text
.
├── AGENTS.md                        # Inherited from template-base; imports .agents/stack-c.md
├── .agents/
│   └── stack-c.md                   # C-specific agent rules, banned APIs, preset workflow
├── .clang-format                    # Deterministic C23 formatting rules
├── .clang-tidy                      # Strict pure-C semantic lint profile
├── .semgrep/
│   └── c-security.yml               # Custom rules banning unsafe C APIs
├── CMakeLists.txt                   # Root project definition (executable or library)
├── CMakePresets.json                # Schema v10 root; includes c-base.json + local.json
├── cmake/
│   ├── CompilerWarnings.cmake       # Strict GCC + Clang warning target
│   ├── Hardening.cmake              # OpenSSF 2025-2026 hardening + reproducible builds
│   ├── Sanitizers.cmake             # ASan/UBSan/LSan/TSan/Fuzz target helpers
│   ├── Coverage.cmake               # GCC gcov/MC/DC & Clang llvm-cov helpers
│   └── presets/
│       ├── c-base.json              # Managed by template-c (do not edit in child)
│       └── local.json               # Extension hook for child templates (embedded/ebpf)
├── nix/
│   └── parts/
│       └── c.nix                    # flake-parts module (devShell, treefmt, checks)
├── policy/
│   ├── c_presets.rego               # Enforces required hardening flags in presets
│   └── c_hardening.rego             # Enforces checksec JSON security properties
├── scripts/
│   ├── verify.sh                    # Inherited dispatcher from template-base
│   └── verify.d/
│       └── c-verify.sh              # C layered gates (--format..--all)
├── include/<pkg>/                   # Public headers (when project_type == library)
├── src/                             # C23 implementation sources
├── tests/                           # CMocka unit & OOM fault-injection tests
├── fuzz/                            # LLVMFuzzerTestOneInput harnesses + seed corpus
└── formal/                          # Optional CBMC / Frama-C proof harnesses
```

---

### 5.1 `.clang-tidy` (profil strict C pur)

```yaml
# Strict clang-tidy configuration for pure C (C11/C17/C23) projects.
# Exclude C++-only check families to prevent noise and false positives.
Checks: >
  -*,
  bugprone-*,
  cert-*,
  clang-analyzer-*,
  misc-*,
  performance-*,
  portability-*,
  readability-*,
  -bugprone-easily-swappable-parameters,
  -clang-analyzer-osx.*,
  -misc-include-cleaner,
  -readability-identifier-length,
  -readability-magic-numbers

WarningsAsErrors: '*'
HeaderFilterRegex: '^(include|src)/.*'
FormatStyle: file

CheckOptions:
  - key: readability-function-cognitive-complexity.Threshold
    value: '25'
  - key: readability-identifier-naming.FunctionCase
    value: lower_case
  - key: readability-identifier-naming.VariableCase
    value: lower_case
  - key: readability-identifier-naming.MacroDefinitionCase
    value: UPPER_CASE
  - key: readability-identifier-naming.ConstantCase
    value: UPPER_CASE
  - key: readability-identifier-naming.TypedefCase
    value: lower_case
  - key: cert-err33-c.WarnOnUnusedReturnValue
    value: 'true'
```

---

### 5.2 `.clang-format` (formatage C23 déterministe)

```yaml
# Deterministic C23 formatting rules based on LLVM style.
BasedOnStyle: LLVM
Language: Cpp
Standard: Latest
IndentWidth: 4
TabWidth: 4
UseTab: Never
ColumnLimit: 100
BreakBeforeBraces: Attach
PointerAlignment: Right
AlignConsecutiveAssignments: None
AlignConsecutiveDeclarations: None
AllowShortFunctionsOnASingleLine: None
AllowShortIfStatementsOnASingleLine: Never
AllowShortLoopsOnASingleLine: false
InsertBraces: true
SortIncludes: CaseSensitive
IncludeBlocks: Regroup
IncludeCategories:
  # Keep the corresponding header first, then system headers, then project headers.
  - Regex: '^<.*\.h>$'
    Priority: 1
  - Regex: '^".*"$'
    Priority: 2
ReflowComments: true
```

---

### 5.3 `CMakePresets.json` (version 10 avec héritage enfant)

```json
{
  "$schema": "https://cmake.org/cmake/help/latest/_downloads/3e2d73bff478d88a7de0de736ba5e361/schema.json",
  "version": 10,
  "$comment": "Root presets file. Extend presets in cmake/presets/local.json without editing this file.",
  "cmakeMinimumRequired": {
    "major": 3,
    "minor": 31,
    "patch": 0
  },
  "include": [
    "cmake/presets/c-base.json",
    "cmake/presets/local.json"
  ]
}
```

**`cmake/presets/c-base.json`** (géré par `template-c`) :

```json
{
  "version": 10,
  "configurePresets": [
    {
      "name": "base",
      "hidden": true,
      "generator": "Ninja",
      "binaryDir": "${sourceDir}/build/${presetName}",
      "cacheVariables": {
        "CMAKE_C_STANDARD": "23",
        "CMAKE_C_STANDARD_REQUIRED": "ON",
        "CMAKE_C_EXTENSIONS": "OFF",
        "CMAKE_EXPORT_COMPILE_COMMANDS": "ON",
        "ENABLE_WERROR": "ON"
      }
    },
    {
      "name": "clang-dev",
      "inherits": "base",
      "displayName": "Clang Debug (Primary compile_commands.json)",
      "cacheVariables": {
        "CMAKE_C_COMPILER": "clang",
        "CMAKE_BUILD_TYPE": "Debug"
      }
    },
    {
      "name": "clang-asan-ubsan",
      "inherits": "clang-dev",
      "displayName": "Clang ASan + UBSan + LSan",
      "cacheVariables": {
        "ENABLE_ASAN": "ON",
        "ENABLE_UBSAN": "ON"
      }
    },
    {
      "name": "clang-tsan",
      "inherits": "clang-dev",
      "displayName": "Clang ThreadSanitizer",
      "cacheVariables": {
        "ENABLE_TSAN": "ON"
      }
    },
    {
      "name": "clang-fuzz",
      "inherits": "clang-asan-ubsan",
      "displayName": "Clang libFuzzer + ASan + UBSan",
      "cacheVariables": {
        "ENABLE_FUZZING": "ON"
      }
    },
    {
      "name": "gcc-debug",
      "inherits": "base",
      "displayName": "GCC Debug (Valgrind and ABI target)",
      "cacheVariables": {
        "CMAKE_C_COMPILER": "gcc",
        "CMAKE_BUILD_TYPE": "Debug"
      }
    },
    {
      "name": "gcc-coverage",
      "inherits": "gcc-debug",
      "displayName": "GCC Coverage + MC/DC",
      "cacheVariables": {
        "ENABLE_COVERAGE": "ON"
      }
    },
    {
      "name": "gcc-analyzer",
      "inherits": "gcc-debug",
      "displayName": "GCC Static Analyzer (-fanalyzer + SARIF)",
      "cacheVariables": {
        "ENABLE_GCC_ANALYZER": "ON"
      }
    },
    {
      "name": "gcc-release-hardened",
      "inherits": "base",
      "displayName": "GCC Hardened Release (OpenSSF baseline)",
      "cacheVariables": {
        "CMAKE_C_COMPILER": "gcc",
        "CMAKE_BUILD_TYPE": "Release",
        "ENABLE_HARDENING": "ON",
        "CMAKE_POSITION_INDEPENDENT_CODE": "ON"
      }
    }
  ],
  "buildPresets": [
    { "name": "clang-dev", "configurePreset": "clang-dev" },
    { "name": "clang-asan-ubsan", "configurePreset": "clang-asan-ubsan" },
    { "name": "clang-tsan", "configurePreset": "clang-tsan" },
    { "name": "clang-fuzz", "configurePreset": "clang-fuzz" },
    { "name": "gcc-debug", "configurePreset": "gcc-debug" },
    { "name": "gcc-coverage", "configurePreset": "gcc-coverage" },
    { "name": "gcc-analyzer", "configurePreset": "gcc-analyzer" },
    { "name": "gcc-release-hardened", "configurePreset": "gcc-release-hardened" }
  ],
  "testPresets": [
    {
      "name": "test-base",
      "hidden": true,
      "output": { "outputOnFailure": true }
    },
    { "name": "clang-dev", "inherits": "test-base", "configurePreset": "clang-dev" },
    {
      "name": "clang-asan-ubsan",
      "inherits": "test-base",
      "configurePreset": "clang-asan-ubsan",
      "environment": {
        "ASAN_OPTIONS": "detect_leaks=1:detect_stack_use_after_return=1:strict_string_checks=1:abort_on_error=1",
        "UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1"
      }
    },
    { "name": "clang-tsan", "inherits": "test-base", "configurePreset": "clang-tsan" },
    { "name": "gcc-coverage", "inherits": "test-base", "configurePreset": "gcc-coverage" }
  ]
}
```

---

### 5.4 `cmake/CompilerWarnings.cmake` et `cmake/Hardening.cmake`

```cmake
# cmake/CompilerWarnings.cmake
# Attach strict GCC and Clang compiler warnings to an INTERFACE target.

function(target_set_strict_warnings target_name)
    option(ENABLE_WERROR "Treat compiler warnings as errors" ON)

    set(COMMON_WARNINGS
        -Wall
        -Wextra
        -Wpedantic
        -Wshadow
        -Wconversion
        -Wsign-conversion
        -Wdouble-promotion
        -Wformat=2
        -Werror=format-security
        -Wstrict-prototypes
        -Wold-style-definition
        -Wmissing-prototypes
        -Wnull-dereference
        -Wundef
        -Wvla
        -Wcast-align=strict
        -Wcast-qual
        -Wwrite-strings
        -Wimplicit-fallthrough
        -Wswitch-enum
        -Wuninitialized
        -Werror=date-time
    )

    set(GCC_ONLY_WARNINGS
        -Wduplicated-cond
        -Wduplicated-branches
        -Wlogical-op
        -Wformat-overflow=2
        -Wformat-truncation=2
        -Wtrampolines
    )

    set(CLANG_ONLY_WARNINGS
        -Wshorten-64-to-32
        -Wcomma
        -Wconditional-uninitialized
        -Wthread-safety
    )

    if(ENABLE_WERROR)
        list(APPEND COMMON_WARNINGS -Werror)
    endif()

    target_compile_options(
        ${target_name}
        INTERFACE
            $<$<C_COMPILER_ID:GNU>:${COMMON_WARNINGS} ${GCC_ONLY_WARNINGS}>
            $<$<C_COMPILER_ID:Clang>:${COMMON_WARNINGS} ${CLANG_ONLY_WARNINGS}>
    )
endfunction()
```

```cmake
# cmake/Hardening.cmake
# Apply OpenSSF 2025-2026 hardening flags and reproducible build mappings.

function(target_enable_hardening target_name is_executable)
    # Strip absolute paths from DWARF debug info and __FILE__ macros.
    target_compile_options(
        ${target_name}
        INTERFACE
            "-ffile-prefix-map=${CMAKE_SOURCE_DIR}=."
            "-ffile-prefix-map=${CMAKE_BINARY_DIR}=build"
    )

    if(NOT ENABLE_HARDENING)
        return()
    endif()

    set(HARDEN_COMPILE_FLAGS
        -O2
        -U_FORTIFY_SOURCE
        -D_FORTIFY_SOURCE=3
        -fstrict-flex-arrays=3
        -ftrivial-auto-var-init=zero
        -fstack-protector-strong
        -fstack-clash-protection
        -fno-delete-null-pointer-checks
        -fno-strict-overflow
    )

    if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|AMD64")
        list(APPEND HARDEN_COMPILE_FLAGS -fcf-protection=full)
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
        list(APPEND HARDEN_COMPILE_FLAGS -mbranch-protection=standard)
    endif()

    set(HARDEN_LINK_FLAGS
        -Wl,-z,relro
        -Wl,-z,now
        -Wl,-z,noexecstack
        -Wl,--as-needed
        -Wl,--no-copy-dt-needed-entries
    )

    if(is_executable)
        list(APPEND HARDEN_COMPILE_FLAGS -fPIE)
        list(APPEND HARDEN_LINK_FLAGS -pie -Wl,-z,nodlopen)
    endif()

    target_compile_options(${target_name} INTERFACE ${HARDEN_COMPILE_FLAGS})
    target_link_options(${target_name} INTERFACE ${HARDEN_LINK_FLAGS})
endfunction()
```

---

### 5.5 `nix/parts/c.nix` (module `flake-parts` héritable)

```nix
# nix/parts/c.nix
# Reusable flake-parts module for template-c and child templates.
{ ... }:
{
  perSystem =
    { pkgs, lib, ... }:
    let
      llvm = pkgs.llvmPackages_20;

      # Base C toolchain packages. Child templates can append to this list.
      cBasePackages = with pkgs; [
        # Build and compilation
        cmake
        ninja
        pkgconf
        gcc15
        llvm.clang
        clang-tools
        ccache
        mold

        # Static analysis, metrics, and ABI
        cppcheck
        codechecker
        python3Packages.lizard
        libabigail

        # Testing, coverage, and dynamic analysis
        cmocka
        gcovr
        valgrind
        aflplusplus

        # Security, policy, and supply chain
        checksec
        semgrep
        conftest
        betterleaks
        syft
        trivy

        # Formatting
        gersemi
      ];
    in
    {
      treefmt = {
        projectRootFile = "flake.nix";
        programs = {
          clang-format = {
            enable = true;
            package = pkgs.clang-tools;
          };
          gersemi.enable = true;
        };
      };

      devShells.default = pkgs.mkShell {
        packages = cBasePackages;

        # Disable Nix cc-wrapper fortify in devShell so -O0 debug and ASan presets build cleanly.
        # Production hardening is enforced explicitly by CMake gcc-release-hardened preset.
        hardeningDisable = [ "fortify" ];

        shellHook = ''
          export CMAKE_GENERATOR=Ninja
        '';
      };
    };
}
```

---

### 5.6 `scripts/verify.d/c-verify.sh` (portes silencieuses en cas de succès)

```bash
#!/usr/bin/env bash
# Silent-on-success verification gate runner for template-c.
# Invoked by template-base scripts/verify.sh with flags:
#   --format | --lint | --unit | --sanitizers | --security | --fuzz | --abi | --all
set -euo pipefail

PROJECT_TYPE="${PROJECT_TYPE:-executable}"
ENABLE_FUZZING="${ENABLE_FUZZING:-false}"
ENABLE_THREADS="${ENABLE_THREADS:-false}"
COV_MIN_LINE="${COV_MIN_LINE:-90}"
COV_MIN_BRANCH="${COV_MIN_BRANCH:-80}"

run_silent() {
    local label="$1"
    shift
    local log_file
    log_file="$(mktemp)"
    if ! "$@" >"${log_file}" 2>&1; then
        printf '[FAIL] %s\n' "${label}" >&2
        cat "${log_file}" >&2
        rm -f "${log_file}"
        return 1
    fi
    rm -f "${log_file}"
}

gate_format() {
    run_silent "format (clang-format + gersemi)" treefmt --fail-on-change
}

gate_lint() {
    run_silent "configure clang-dev" cmake --preset clang-dev
    run_silent "build clang-dev (-Werror)" cmake --build --preset clang-dev
    # Run clang-tidy across all C translation units using Clang compile_commands.json.
    run_silent "clang-tidy" bash -c '
        mapfile -t files < <(find src -type f -name "*.c" | sort)
        [ "${#files[@]}" -eq 0 ] || clang-tidy -p build/clang-dev --quiet "${files[@]}"
    '
    run_silent "cppcheck" cppcheck \
        --project=build/clang-dev/compile_commands.json \
        --enable=warning,style,performance,portability \
        --inconclusive --check-level=normal --inline-suppr \
        --error-exitcode=1 --suppress=missingIncludeSystem --quiet
    run_silent "lizard complexity" lizard -C 15 -L 80 -a 6 -w src/
}

gate_unit() {
    run_silent "configure gcc-coverage" cmake --preset gcc-coverage
    run_silent "build gcc-coverage" cmake --build --preset gcc-coverage
    run_silent "ctest (CMocka)" ctest --preset gcc-coverage
    run_silent "gcovr thresholds" gcovr \
        --root . --filter 'src/' \
        --fail-under-line "${COV_MIN_LINE}" \
        --fail-under-branch "${COV_MIN_BRANCH}" \
        --txt-summary
}

gate_sanitizers() {
    run_silent "configure clang-asan-ubsan" cmake --preset clang-asan-ubsan
    run_silent "build clang-asan-ubsan" cmake --build --preset clang-asan-ubsan
    run_silent "ctest (ASan+UBSan+LSan)" ctest --preset clang-asan-ubsan

    if [ "${ENABLE_THREADS}" = "true" ]; then
        run_silent "configure clang-tsan" cmake --preset clang-tsan
        run_silent "build clang-tsan" cmake --build --preset clang-tsan
        run_silent "ctest (TSan)" ctest --preset clang-tsan
    fi
}

gate_security() {
    run_silent "configure gcc-analyzer" cmake --preset gcc-analyzer
    run_silent "build gcc-analyzer (-fanalyzer)" cmake --build --preset gcc-analyzer

    run_silent "configure gcc-release-hardened" cmake --preset gcc-release-hardened
    run_silent "build gcc-release-hardened" cmake --build --preset gcc-release-hardened

    # Verify compiled binary hardening properties against Rego policy.
    run_silent "checksec + conftest" bash -c '
        bin="$(find build/gcc-release-hardened -maxdepth 2 -type f -executable | head -n 1)"
        [ -n "${bin}" ] || { echo "No hardened binary found"; exit 1; }
        checksec --format=json --file="${bin}" | conftest test -p policy/c_hardening.rego -
    '
    run_silent "conftest CMakePresets policy" conftest test -p policy/c_presets.rego cmake/presets/c-base.json
    run_silent "semgrep C security" semgrep --config .semgrep/c-security.yml --error --quiet src/ include/
    run_silent "betterleaks secrets" betterleaks detect --no-banner --exit-code 1
}

gate_fuzz() {
    [ "${ENABLE_FUZZING}" = "true" ] || return 0
    run_silent "configure clang-fuzz" cmake --preset clang-fuzz
    run_silent "build clang-fuzz" cmake --build --preset clang-fuzz
    run_silent "libFuzzer smoke run" bash -c '
        for fuzzer in build/clang-fuzz/fuzz/fuzz_*; do
            [ -x "${fuzzer}" ] || continue
            "${fuzzer}" fuzz/corpus -max_total_time=15 -rss_limit_mb=2048
        done
    '
}

gate_abi() {
    [ "${PROJECT_TYPE}" = "library" ] || return 0
    [ -f "abi/baseline.abi" ] || return 0
    run_silent "configure gcc-debug (ABI)" cmake --preset gcc-debug
    run_silent "build gcc-debug (ABI)" cmake --build --preset gcc-debug
    run_silent "abidiff check" bash -c '
        so="$(find build/gcc-debug -maxdepth 2 -type f -name "*.so" | head -n 1)"
        abidiff abi/baseline.abi "${so}"
    '
}

for arg in "$@"; do
    case "${arg}" in
        --format) gate_format ;;
        --lint) gate_lint ;;
        --unit) gate_unit ;;
        --sanitizers) gate_sanitizers ;;
        --security) gate_security ;;
        --fuzz) gate_fuzz ;;
        --abi) gate_abi ;;
        --all)
            gate_format
            gate_lint
            gate_unit
            gate_sanitizers
            gate_security
            gate_fuzz
            gate_abi
            ;;
        *)
            printf 'Unknown gate: %s\n' "${arg}" >&2
            exit 2
            ;;
    esac
done
```

---

### 5.7 `policy/c_hardening.rego` (validation OPA/Conftest sur `checksec`)

```rego
# policy/c_hardening.rego
# Enforce mandatory ELF binary hardening flags reported by checksec --format=json.
package main

deny[msg] if {
    some bin, props in input
    props.relro != "full"
    msg := sprintf("Binary %s must enable Full RELRO (found: %s)", [bin, props.relro])
}

deny[msg] if {
    some bin, props in input
    props.canary != "yes"
    msg := sprintf("Binary %s must enable Stack Canary (found: %s)", [bin, props.canary])
}

deny[msg] if {
    some bin, props in input
    props.nx != "yes"
    msg := sprintf("Binary %s must enable NX stack (found: %s)", [bin, props.nx])
}

deny[msg] if {
    some bin, props in input
    props.pie != "yes"
    props.pie != "dso"
    msg := sprintf("Binary %s must be PIE or DSO (found: %s)", [bin, props.pie])
}

deny[msg] if {
    some bin, props in input
    props.rpath != "no"
    msg := sprintf("Binary %s must not embed insecure RPATH (found: %s)", [bin, props.rpath])
}
```

---

### 5.8 `.agents/stack-c.md` (consignes opérationnelles concises pour agents IA)

```markdown
# C Stack Rules (C23 Strict Harness)

## Mandatory Workflow
1. Always configure and build through `CMakePresets.json` (`cmake --preset clang-dev`). Never invoke `gcc` or `clang` directly.
2. Keep `build/clang-dev/compile_commands.json` updated before running `clang-tidy` or `cppcheck`.
3. Run `./scripts/verify.sh --format --lint --sanitizers` after every C code change.
4. Run `./scripts/verify.sh --all` before reporting a task as complete.

## Forbidden C APIs and Constructs
- Never use `gets`, `strcpy`, `strcat`, `sprintf`, `vsprintf`, `strncpy`, `strtok`, `scanf("%s")`, `atoi`, `atol`, `atof`, `rand`, `srand`, `system`, `mktemp`, or `tmpnam`.
- Never use Variable-Length Arrays (VLAs). Use fixed compile-time bounds or checked heap allocation.
- Never use `__DATE__` or `__TIME__` macros.

## Mandatory Safety Patterns
- Use `size_t` for object sizes and array indices. Never write reverse loops with `i >= 0` on unsigned counters.
- Check every multiplication or addition used in allocation sizes with C23 `<stdckdint.h>` (`ckd_mul`, `ckd_add`).
- Initialize every local variable at declaration (`= {0}` or `= {}` in C23).
- Check every return value from `malloc`, `calloc`, `realloc`, `snprintf`, and I/O calls.
- Release resources through a single `goto cleanup;` exit path in every function that acquires heap memory, file descriptors, or locks.
- Mark every internal function and global variable `static`. Export public library symbols only through the project export macro.
- Add CMocka tests covering both nominal paths and failure paths (including allocation failures via `-Wl,--wrap=malloc`).
```
