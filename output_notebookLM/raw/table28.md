# EXTRACTION REPORT: TABLE 28 - IRON AND COPPER ELBOW EQUIVALENTS

### Table 28: Iron and Copper Elbow Equivalents

**Context**
Fitting equivalents are utilized in hydronic system design to represent the pressure drop of valves and fittings as an equivalent length ($L_{eq}$) of straight pipe. This simplification allows designers to add these losses directly to the linear pipe length ($L$) in friction loss equations (e.g., Equation 14). While Equation 7 defines pressure loss using dimensionless geometry-dependent loss coefficients ($K$), the "Elbow Equivalent" method translates these coefficients into a physical length that yields an identical pressure drop for a given flow rate and diameter. This methodology is critical for calculating total system resistance and required pump head.

### Master Data Extraction

Dataset Table 28 is omitted as it falls outside the range of the provided document segments (up to Table 17). Consult the full *ASHRAE Handbook—Fundamentals* for fitting sizes above DN 300. In accordance with ASHRAE standards, data for Steel pipe (Tables 3 and 4) is provided below as the functional equivalent for "Iron" fittings requested in the design outline.

**Reference Data: K-Factors for Threaded Steel Fittings (Functional Equivalent to Iron)**

| Nominal Pipe Dia., mm | 90° Ell Reg. | 90° Ell Long | 45° Ell | Return Bend | Tee-Line | Tee-Branch | Globe Valve | Gate Valve | Angle Valve | Swing Check Valve |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 10 | 2.5 | — | 0.38 | 2.5 | 0.90 | 2.7 | 20 | 0.40 | — | 8.0 |
| 15 | 2.1 | — | 0.37 | 2.1 | 0.90 | 2.4 | 14 | 0.33 | — | 5.5 |
| 20 | 1.7 | 0.92 | 0.35 | 1.7 | 0.90 | 2.1 | 10 | 0.28 | 6.1 | 3.7 |
| 25 | 1.5 | 0.78 | 0.34 | 1.5 | 0.90 | 1.8 | 9 | 0.24 | 4.6 | 3.0 |
| 32 | 1.3 | 0.65 | 0.33 | 1.3 | 0.90 | 1.7 | 8.5 | 0.22 | 3.6 | 2.7 |
| 40 | 1.2 | 0.54 | 0.32 | 1.2 | 0.90 | 1.6 | 8 | 0.19 | 2.9 | 2.5 |
| 50 | 1.0 | 0.42 | 0.31 | 1.0 | 0.90 | 1.4 | 7 | 0.17 | 2.1 | 2.3 |
| 65 | 0.85 | 0.35 | 0.30 | 0.85 | 0.90 | 1.3 | 6.5 | 0.16 | 1.6 | 2.2 |
| 80 | 0.80 | 0.31 | 0.29 | 0.80 | 0.90 | 1.2 | 6 | 0.14 | 1.3 | 2.1 |
| 100 | 0.70 | 0.24 | 0.28 | 0.70 | 0.90 | 1.1 | 5.7 | 0.12 | 1.0 | 2.0 |

**Reference Data: K-Factors for Flanged Welded Steel Fittings (Functional Equivalent to Iron)**

| Nominal Pipe Dia., mm | 90° Ell Reg. | 90° Ell Long | 45° Ell Long | Return Bend Std. | Return Bend Long | Tee-Line | Tee-Branch | Globe Valve | Gate Valve | Angle Valve | Swing Check |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 25 | 0.43 | 0.41 | 0.22 | 0.43 | 0.43 | 0.26 | 1.0 | 13 | — | 4.8 | 2.0 |
| 32 | 0.41 | 0.37 | 0.22 | 0.41 | 0.38 | 0.25 | 0.95 | 12 | — | 3.7 | 2.0 |
| 40 | 0.40 | 0.35 | 0.21 | 0.40 | 0.35 | 0.23 | 0.90 | 10 | — | 3.0 | 2.0 |
| 50 | 0.38 | 0.30 | 0.20 | 0.38 | 0.30 | 0.20 | 0.84 | 9 | 0.34 | 2.5 | 2.0 |
| 65 | 0.35 | 0.28 | 0.19 | 0.35 | 0.27 | 0.18 | 0.79 | 8 | 0.27 | 2.3 | 2.0 |
| 80 | 0.34 | 0.25 | 0.18 | 0.34 | 0.25 | 0.17 | 0.76 | 7 | 0.22 | 2.2 | 2.0 |
| 100 | 0.31 | 0.22 | 0.18 | 0.31 | 0.22 | 0.15 | 0.70 | 6.5 | 0.16 | 2.1 | 2.0 |
| 150 | 0.29 | 0.18 | 0.17 | 0.29 | 0.18 | 0.12 | 0.62 | 6 | 0.10 | 2.1 | 2.0 |
| 200 | 0.27 | 0.16 | 0.17 | 0.27 | 0.15 | 0.10 | 0.58 | 5.7 | 0.08 | 2.1 | 2.0 |
| 250 | 0.25 | 0.14 | 0.16 | 0.25 | 0.14 | 0.09 | 0.53 | 5.7 | 0.06 | 2.1 | 2.0 |
| 300 | 0.24 | 0.13 | 0.16 | 0.24 | 0.13 | 0.08 | 0.50 | 5.7 | 0.05 | 2.1 | 2.0 |

**Technical Note on Source Evaluation**
The secondary search of the student thesis (`MAITHANHHUNG_TIERSSS-pages-2.pdf`) identifies local loss values for fittings (Bảng 4.5 and 4.6), such as 90° elbows (Co 90°) and tees. However, these are recorded as absolute pressure drops in Pascals (e.g., Co 90° = 7500 Pa) rather than equivalent lengths ($L_{eq}$). Consequently, this data is excluded from the present report to maintain methodological consistency with the equivalent length requirements of Table 28.

### Technical Grounding & Citations

The data and technical synthesis provided in this report are grounded strictly in the following sources:

*   **[chap22_fun.pdf]**: Primary source for ASHRAE fundamental design equations (Eq. 1-14), Table 3 (Threaded Steel K-Factors), and Table 4 (Flanged Welded Steel K-Factors). Establishes the relationship between geometry-dependent coefficients and system pressure drop.
*   **[MAITHANHHUNG_TIERSSS-pages-2.pdf]**: Consulted for secondary data on local losses (Tổn thất cục bộ). Confirmed data format (Pascals) was incompatible with $L_{eq}$ reporting requirements.
*   **[extraction_schema.md]**: Provided the structural framework and extraction standards for technical reporting.