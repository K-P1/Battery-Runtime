<!--
Path: CODEBASE_STRUCTURE.md
Purpose: Automatically generated repository structure, file catalog, and metadata validation report.
Last changed: 2026-12-25, regenerated repository structure and metadata catalog.
Run: python tools/map_codebase.py
-->

# Codebase Structure and Catalog

> Automatically generated from the current repository. Do not manually edit this file.

## Repository

- Name: `Battery-Runtime`
- Generated: `2026-12-25T07:08:02+01:00`
- Filtering: `Git tracked/unignored files`
- Git branch: `main`
- Git revision: `147046234a23`

## Part 1: Compact File Tree

```text
Battery-Runtime/
├── .vscode/
│   └── settings.json
├── .gitignore
├── app.js
├── build.py
├── index.html
├── README.md
├── replacement_plan.tsv
├── requirements.txt
├── style.css
└── test.py
```

## Part 2: File Catalog

Catalog metadata is extracted only from the leading metadata comment in each file. Responsibilities are never inferred from filenames or implementation contents.

### Catalog Validation

- Cataloged files: 10
- Text/header-capable files: 10
- Headers found: 4
- Complete valid headers: 3
- Files with header warnings: 7
- Binary/non-UTF-8/symlink files without inspected headers: 0

#### Header Warnings

- `.gitignore`: Missing top-of-file metadata comment.
- `.vscode/settings.json`: Missing top-of-file metadata comment.
- `app.js`: Missing top-of-file metadata comment.
- `index.html`: Missing top-of-file metadata comment.
- `README.md`: Declared path does not match actual repository path: README.md | Purpose: Standalone Battery Run source and rebuild instructions | Last changed: 2026-12-25, document v1.3 manual development
- `README.md`: Missing Purpose metadata.
- `README.md`: Missing Last changed metadata.
- `replacement_plan.tsv`: Missing top-of-file metadata comment.
- `style.css`: Missing top-of-file metadata comment.

### Catalog Entries

### `.gitignore`

- Metadata: missing top-of-file metadata comment.

### `.vscode/settings.json`

- Metadata: missing top-of-file metadata comment.

### `app.js`

- Metadata: missing top-of-file metadata comment.

### `build.py`

- Purpose: Assemble standalone Android manifest, DEX wrapper and signed APK without SDK
- Last changed: 2026-12-25, bump APK to version 1.3 with existing signing identity

### `index.html`

- Metadata: missing top-of-file metadata comment.

### `README.md`

- Declared path: `README.md | Purpose: Standalone Battery Run source and rebuild instructions | Last changed: 2026-12-25, document v1.3 manual development`
- Header warning: Declared path does not match actual repository path: README.md | Purpose: Standalone Battery Run source and rebuild instructions | Last changed: 2026-12-25, document v1.3 manual development
- Header warning: Missing Purpose metadata.
- Header warning: Missing Last changed metadata.

### `replacement_plan.tsv`

- Metadata: missing top-of-file metadata comment.

### `requirements.txt`

- Purpose: Python dependencies for building and testing Battery Run
- Last changed: 2026-12-25, record versions used for v1.3

### `style.css`

- Metadata: missing top-of-file metadata comment.

### `test.py`

- Purpose: Browser regression tests for Battery Run
- Last changed: 2026-12-25, verify discharge sliders, direct charging readings, solar load allocation and migration

### Repository Statistics

- Files: 10
- Directories: 1
- Kotlin/Java source files: 0
- SQLDelight files: 0
- Text lines: 2,279

#### File Types

- `.py`: 2
- `[no extension]`: 1
- `.json`: 1
- `.js`: 1
- `.html`: 1
- `.md`: 1
- `.tsv`: 1
- `.txt`: 1
- `.css`: 1

### Catalog Contract

Preferred metadata format:

```text
Path: repository/relative/path.ext
Purpose: One-line responsibility description.
Last changed: YYYY-MM-DD, concise description of the latest change.
Run: optional command
Action: optional operational note
```

The legacy positional format is also accepted when the first comment line is a path and the second is the purpose. `Run:` and `Action:` may appear more than once. The declared path is checked against the actual repository-relative path.

The generated output file is always excluded from its own map. When Git is available, tracked files plus unignored untracked files are used so local secrets and ignored/generated content do not pollute the map. If Git is unavailable, the script falls back to a pruned filesystem scan.
