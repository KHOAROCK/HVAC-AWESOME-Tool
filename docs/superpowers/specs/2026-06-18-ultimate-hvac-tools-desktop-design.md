# Design Doc: Ultimate HVAC Tools Desktop Strategy

**Date:** 2026-06-18
**Scope:** Long-term product direction for evolving the current Streamlit/Python HVAC calculator into a desktop engineering suite that is practical, explainable, and ready for future Revit integration.
**Primary Constraint:** The existing Python project is a trusted engineering reference and must be preserved as the baseline source of behavior while the product evolves.

---

## 1. Product Goal

Build an "ultimate tools" HVAC engineering application for practical design work:

- fast enough for daily engineering use
- clear enough that a lecturer or reviewer can understand what the software is doing by clicking through it
- guided enough that junior engineers do not get lost
- strict enough to catch unreasonable inputs through sanity checks and recommendations
- structured enough that the product can later plug into Revit and automation workflows

This product is not trying to beat academic tools by exposing every theoretical parameter first. Its advantage is:

- guided workflow
- practical defaults
- explainable recommendations
- strong sanity checks
- reusable engineering logic

---

## 2. Product Principles

### 2.1 Practical over academic

The application should prioritize real design decisions that save time for working engineers. Features should help users answer questions like:

- is this airflow reasonable?
- is this selected duct size too aggressive?
- is this grille size realistic?
- is this ESP result suspicious?
- what value should I try next?

Deep theory is still valuable, but it should support the workflow rather than dominate the interface.

### 2.2 Explainable outputs

Every important recommendation should be traceable to one of these sources:

- explicit engineering formulas
- curated rules of thumb
- internal sizing heuristics
- referenced source material

The user should not feel that the application is inventing a number without context.

### 2.3 Hybrid usability

The product should use a hybrid interaction model:

- a compact main workspace for experienced users
- optional guided steps, warnings, and explanations for newer users

This avoids the two common failures:

- expert-hostile wizard software
- beginner-hostile calculator grids

### 2.4 Revit-ready from day one

The first desktop release does not need to run inside Revit, but the architecture must assume that future integration will happen.

That means:

- no critical engineering logic inside UI event handlers
- stable module contracts for inputs and outputs
- clear separation between calculation services and presentation
- no dependence on Streamlit-specific state patterns in the long-term design

---

## 3. Recommended Platform Strategy

### 3.1 Chosen direction

Use a **C# desktop application as the long-term primary product shell**, with a **hybrid calculation layer**:

- stable modules are gradually ported to C#
- experimental or not-yet-clean modules continue to run from Python temporarily

### 3.2 Why this is the recommended direction

This direction best matches the stated goals:

- C# is a natural foundation for future Revit API integration
- desktop UX is easier to present, review, and iterate on for engineering workflows
- the current Python code can still deliver value immediately as a reference and transitional engine
- the team avoids a risky full rewrite before the product architecture is mature

### 3.3 Alternatives considered

#### Alternative A: Stay on Streamlit/web as the main product

Pros:

- quick to ship
- low friction for demos

Cons:

- weaker long-term fit for Revit-native workflows
- less control over rich desktop engineering UX
- packaging and integration path become less coherent over time

#### Alternative B: Full rewrite to C# immediately

Pros:

- cleaner final technology stack
- strongest long-term purity

Cons:

- high rewrite risk
- slower feedback loop
- likely loss of trusted behavior from the current Python implementation

#### Alternative C: C# shell plus hybrid engines

Pros:

- best balance of speed, safety, and architecture
- preserves trusted Python logic
- opens the door to phased native migration

Cons:

- more integration complexity in early phases
- requires careful contract design between desktop shell and Python services

**Recommendation:** Alternative C.

---

## 4. Role of the Existing Python Project

The current repository is not disposable prototype code. It should be treated as:

- the current engineering reference implementation
- the behavior baseline for future validation
- the first source of heuristics, sanity checks, and recommendation logic
- the inventory of modules to classify into stable vs experimental

### 4.1 What to preserve

The existing Python project should remain the first place to study:

- duct sizing and network behavior
- grille sizing and recommendation behavior
- sanity checks already embedded in the workflow
- practical input/output flows that already feel useful

### 4.2 What not to do

Do not:

- rewrite all Python logic blindly into C#
- assume every current module deserves equal priority
- treat the current Streamlit UI structure as the final product architecture

### 4.3 Migration stance

The Python codebase should be used in three ways:

1. as a reference for expected outputs
2. as a temporary execution engine for modules not yet ported
3. as a discovery layer for useful heuristics and edge-case checks

---

## 5. Functional Priorities

The desktop suite should cover these module families in the product vision:

- duct sizing and duct network
- ESP and fitting loss
- smoke tools
- ventilation and IAQ
- psychrometric tools
- grille and diffuser tools

Pipe and hydronic support should be anticipated in the architecture, but not forced into the first implementation phase.

### 5.1 Initial practical focus

Based on current usage and user value, the highest-value areas are:

1. duct sizing and network
2. grille and air diffusion
3. ESP and fitting loss cleanup

These should anchor the credibility of the suite before broader expansion.

---

## 6. Feature Philosophy by Module

Each module should not behave like a raw formula page. It should behave like a guided engineering workspace containing:

- input fields
- unit-aware validation
- sanity warnings
- recommended values or ranges
- calculated results
- optional charts or supporting visuals
- short reasoning or explanation where useful

### 6.1 Desired output style

A good result screen should answer:

- what was entered?
- what was assumed?
- what was calculated?
- what looks okay?
- what looks suspicious?
- what should the engineer consider adjusting next?

### 6.2 Sanity checks as a first-class feature

Sanity checks are a core differentiator, not a side feature.

Examples:

- warn when velocities exceed practical ranges
- warn when dimensions imply unrealistic aspect ratios
- detect suspicious pressure drop outcomes
- suggest duct sizes near a practical standard
- recommend grille selections that better fit the airflow

This should be visible in the product narrative and the architecture.

---

## 7. User Experience Direction

### 7.1 Interface style

The application should feel like an engineering suite:

- minimal decorative clutter
- icons used sparingly
- dense but readable layout
- fast data entry
- clear visual grouping of decisions, results, and warnings

### 7.2 Interaction model

Choose a hybrid experience:

- a main screen that stays compact and efficient
- expandable guidance for first-time or uncertain users
- review panels that explain recommendations without forcing a wizard on experts

### 7.3 Base module layout

Recommended default structure for each tool page:

- module selector or sidebar navigation
- input panel
- result panel
- warning/recommendation panel
- optional chart/report panel

This structure should stay consistent across modules so users can transfer familiarity.

---

## 8. Knowledge and Source-of-Truth Layer

The product should include a knowledge companion layer, but it must not replace the engineering engine.

### 8.1 Recommended role for NotebookLM or similar tooling

NotebookLM-based tooling is appropriate for:

- explaining source rationale
- tracing rules of thumb back to notes or standards
- helping users understand recommendations
- supporting training and onboarding

### 8.2 What the knowledge layer must not do

It must not be the final authority for:

- numerical engineering results
- deterministic sizing outputs
- pass/fail decisions that belong to the calculation engine

### 8.3 Architecture implication

The system should keep these concerns separate:

- engineering core decides results
- knowledge layer explains results
- UI layer presents and guides

---

## 9. Revit and Automation Readiness

### 9.1 Long-term integration target

The product should be easy to evolve into:

- a standalone desktop application
- a Revit-connected engineering tool
- a future add-in or automation companion

### 9.2 Design rule for future Revit integration

Future Revit integration should call application services and shared domain logic, not duplicate engineering logic inside plugin code.

This means the future Revit layer should act as:

- input collector from model/context
- adapter to application services
- presenter of returned results

### 9.3 External ecosystem alignment

The following kinds of tools are valuable in the roadmap, but they are support layers rather than product foundations:

- Revit object inspection tools such as RevitLookup
- Revit automation and MCP bridges
- Dynamo-based automation helpers

They should accelerate workflows, not dictate the core architecture.

---

## 10. Architectural Proposal

### 10.1 High-level structure

Recommended long-term structure:

- `Core.Domain`
  - entities, units, engineering rules, constraints
- `Core.Application`
  - module workflows, orchestration, validation, recommendation services
- `Adapters.Python`
  - bridges to existing Python modules
- `Desktop.App`
  - desktop UI shell and module pages
- `Knowledge`
  - source references, rationale lookups, explanation helpers
- `Revit.Integration`
  - future integration layer

### 10.2 Responsibility boundaries

#### Domain

Contains:

- formulas
- engineering objects
- standards-related rules
- unit logic

Should not contain:

- UI code
- Streamlit state behavior
- desktop widget logic

#### Application

Contains:

- user-facing workflows
- input validation
- recommendation pipelines
- sanity checks
- output composition

#### Adapters

Contain:

- calls into Python engines
- translation between Python data and desktop contracts
- compatibility handling

#### Desktop

Contains:

- layout
- navigation
- page composition
- charts and interaction affordances

### 10.3 Contract-first module design

Every module should define explicit input and output contracts before porting or integrating logic.

For example, an ESP module should specify:

- required inputs
- optional assumptions
- intermediate values worth exposing
- warnings
- recommendations
- final outputs

This allows:

- stable desktop UI wiring
- easy testing against Python reference behavior
- future Revit adapters that do not depend on UI internals

---

## 11. Guidance from `python-hvac`

The `python-hvac` repository is broad and useful, but it should be adopted selectively.

### 11.1 Strong candidates to learn from or integrate conceptually

- `fluid_flow`
- `air_diffusion`
- `fluids`
- example datasets and notebooks used for validation

These are the most aligned with the current product strengths and future roadmap.

### 11.2 Good references for later phases

- `air_conditioning`
- `cooling_load_calc`
- `hydronics`
- `refrigerant_piping`

These should influence roadmap planning but not overload the first desktop phase.

### 11.3 Modules not suited for immediate product focus

Research-heavy or highly specialized areas should not lead the initial product experience unless a direct practical need appears.

---

## 12. Phase Roadmap

### Phase 1: Desktop foundation

- create the C# desktop repository
- build shell navigation and shared module page layout
- define contracts for the major module families
- connect the first Python-backed modules
- establish a validation harness against current Python outputs

### Phase 2: Module stabilization

- classify current Python modules as stable, refactor-needed, or experimental
- improve weak areas such as ESP
- formalize sanity checks and recommendation logic
- add curated sample cases and regression tests

### Phase 3: Revit-ready application layer

- finalize service boundaries for future Revit callers
- define adapter patterns for model-driven inputs
- prototype one narrow Revit-connected workflow if useful

### Phase 4: Expansion and automation

- add automation helpers for engineering production work
- begin pipe and hydronic expansion
- connect knowledge tooling more deeply for explainable assistance

---

## 13. Non-Goals for the First Phase

The first phase should not try to:

- fully replace every engineering tool the user has seen
- port every Python module to C#
- implement the full Revit add-in immediately
- become overly academic or standards-exhaustive
- prioritize flashy visuals over usability

The first phase succeeds if it creates a credible desktop suite foundation with trustworthy behavior and a clear path forward.

---

## 14. Verification Strategy

The desktop migration must protect trusted behavior from the Python project.

### 14.1 Verification sources

- current Python outputs from representative cases
- curated sample cases from the user's real workflow
- trusted engineering expectations and practical ranges
- selected examples and references from `python-hvac`

### 14.2 Required checks

- result parity for migrated modules
- warning parity for sanity checks where appropriate
- contract-level tests for each module
- user-facing review of whether recommendations are understandable

### 14.3 Product acceptance lens

A feature is not complete merely because it computes. It must also be:

- understandable
- reviewable
- practical
- robust against obvious misuse

---

## 15. Final Recommendation

Proceed with a **C# desktop engineering suite** designed around **shared application contracts** and **selective reuse of the current Python codebase**.

Treat the current Python project as the engineering reference foundation.

Prioritize:

- duct sizing and network
- grille and diffuser logic
- ESP cleanup
- explainable sanity checks
- Revit-ready service boundaries

This direction gives the best balance between:

- short-term credibility
- long-term maintainability
- future Revit integration
- practical value for working and junior engineers
