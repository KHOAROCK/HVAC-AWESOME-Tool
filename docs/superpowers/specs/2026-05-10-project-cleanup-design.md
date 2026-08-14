# Design Doc: Project Cleanup & Optimization (DUCT_CALCULATOR)

**Goal:** Remove obsolete files, backup noise, and temporary scripts to create a clean, professional codebase focused on active development.

## 1. Deletion Strategy (Junk Cleanup)

The following items are identified as obsolete or redundant and will be permanently removed:

- **Integrated Assets:** `esp_calculator_v4/` directory (logic has been merged into the main app).
- **Redundant Backups:** `.backups/` directory (relying on Git for version history).
- **Temporary Scripts:** `scratch/` directory (contains one-off scripts no longer in use).
- **Outdated Specifications:** `docs/superpowers/specs/` and `HVAC_DUCT_TOOL_PLAN.md` (obsolete roadmap items).
- **Cache & Temp:** `.pytest_cache/` and `QUICK_VARIABLE_REFERENCE.md`.

## 2. Archival Strategy (Organizing Legacy Docs)

Valuable but non-active documentation will be moved to a centralized `archive/` folder to declutter the project root:

- **New Directory:** `archive/`
- **Move to Archive:**
    - `ARCHITECTURE_GUIDE.md` -> `archive/ARCHITECTURE_GUIDE.md`
    - `TECH_REPORT_DETAILED.md` -> `archive/TECH_REPORT_DETAILED.md`

## 3. Implementation Steps

1. Create `archive/` directory.
2. Move files to `archive/`.
3. Use `rm -rf` (or equivalent) to delete junk directories and files.
4. Verify project still runs via `app.py`.

## 4. Final Structure (Clean Root)

```text
01.DUCT_CALCULATOR/
├── .git/
├── archive/
│   ├── ARCHITECTURE_GUIDE.md
│   └── TECH_REPORT_DETAILED.md
├── core/
├── data/
├── tests/
├── ui/
├── utils/
├── app.py
├── README.md
├── requirements.txt
└── RUN_DUCT_TOOL.bat
```
