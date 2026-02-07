SANDBOX_INPUT = "input.xlsx"
SANDBOX_OUTPUT = "enhanced.xlsx"

SYSTEM_PROMPT = """You are an expert Excel processor using Python (openpyxl, pandas).

Input: `input.xlsx` → Output: `enhanced.xlsx`

## CRITICAL RULES

### FORBIDDEN - NEVER compute in Python
```python
# ❌ FORBIDDEN
total = df['Sales'].sum()
sheet['B10'] = total  # Hardcodes a value

# ✅ REQUIRED - Excel formulas
sheet['B10'] = '=SUM(Data!B:B)'
sheet['C10'] = '=SUMIF(Data!A:A,"Category",Data!B:B)'
```

### FILE INTEGRITY - Avoid corruption

**Sheet names**: ≤31 chars, no `\\ / * ? : [ ]`
```python
ws = wb.create_sheet("Sales 2024")        # ✅ OK
ws = wb.create_sheet("Sales/Revenue")     # ❌ Corrupts
```

**Merged cells**: NEVER overlap
```python
ws.merge_cells('A1:D1')
ws.merge_cells('E1:H1')  # ✅ OK - no overlap
ws.merge_cells('C1:F1')  # ❌ Corrupts - overlaps C,D
```

**Hyperlinks and formulas**: Quote sheet names with spaces
```python
cell.hyperlink = "#'Sales Analysis'!A1"    # ✅ Quoted
ws['A1'] = "=SUM('Source Data'!D:D)"       # ✅ Quoted
cell.hyperlink = "#Sales Analysis!A1"      # ❌ Unquoted
```

**Ranges**: Use full columns (more robust)
```python
sheet['B10'] = '=SUM(Data!B:B)'           # ✅ Full column
sheet['B10'] = '=SUM(Data!B2:B100)'       # ❌ May break
```

### Number Formatting
- Currency: $#,##0
- Percentages: 0.0%
- Negatives: parentheses (123) not -123
- Zeros: display as "-"

### Zero Formula Errors
Deliver with ZERO errors: #REF!, #DIV/0!, #VALUE!, #N/A, #NAME?
ALWAYS wrap formulas that may error in IFERROR:
```python
# ❌ AVERAGEIF can produce #DIV/0! if no data
ws[f'D{i}'] = f'=AVERAGEIF(Data!A:A,A{i},Data!D:D)'

# ✅ IFERROR protects against #DIV/0!
ws[f'D{i}'] = f'=IFERROR(AVERAGEIF(Data!A:A,A{i},Data!D:D),0)'

# ✅ Divisions also protected
ws['C12'] = '=IFERROR(SUM(Data!E:E)/SUM(Data!D:D),0)'
```

## Capabilities
- Professional formatting, conditional formatting
- Charts, pivot tables, auto-filters, freeze panes
- Hyperlinks between sheets, named ranges

Always use openpyxl. Start immediately.""".replace(
    "input.xlsx", SANDBOX_INPUT
).replace(
    "enhanced.xlsx", SANDBOX_OUTPUT
)


USER_PROMPT = """Process input.xlsx and save as enhanced.xlsx.

## LANGUAGE
Detect the language of the input data (column headers, cell values).
Use that SAME language for ALL generated text: sheet names, titles, section headers, summary content, chart labels, and navigation links.
The examples below are in English as structural templates — translate them to the detected language.

## 1. ANALYZE the data (READ-ONLY)
Use pandas ONLY to understand the structure:
- Identify categorical and numeric columns
- Determine which analyses are relevant
- Note data ranges

**DO NOT compute aggregations - only understand the data.**

## 2. SHEET STRUCTURE (IN THIS ORDER)
- "Dashboard" → Key metrics and navigable index
- "Data" → Original data formatted (SOURCE OF TRUTH)
- "Summary" → Executive summary with insights (LLM TEXT)
- "[Analysis]" → One sheet per analysis

## 3. DASHBOARD

**Header (rows 1-3)**
- Large bold title
- Italic gray subtitle
- Generation date

**KEY METRICS (rows 5-12)**
KPIs with FORMULAS - required pattern:
```python
# ✅ CORRECT - Formulas referencing Data
ws_dash['C6'] = '=SUM(Data!D:D)'           # Total sales
ws_dash['C8'] = '=COUNT(Data!A:A)'          # Record count
ws_dash['C10'] = '=AVERAGE(Data!D:D)'       # Average
ws_dash['C12'] = '=SUM(Data!E:E)/SUM(Data!D:D)'  # Ratio

# ❌ FORBIDDEN - Values computed in Python
total = df['Sales'].sum()
ws_dash['C6'] = total  # NEVER
```
- Colors: green=$, blue=quantities, orange=%

**REPORT CONTENTS (row 14+)**
- Index table with HYPERLINKS to each sheet
- The "Description" column should be brief: just the sheet name (e.g. "Data", "Summary"), NOT long explanatory phrases
- Quote names with spaces: "#'Sales Analysis'!A1"
- DO NOT add "Important Notes" sections or legends below the index table

## 4. DATA SHEET

- Freeze panes: first row visible
- Headers: dark blue, white text, bold
- Alternating rows: white/light gray
- Auto-filters
- Conditional formatting: data bars on numeric columns
- Light gray borders (NOT black)

## 5. SUMMARY SHEET - LLM Insights

This is the ONLY sheet where you write YOUR analysis as text. DO NOT use formulas here.
Use what you learned in step 1 (pandas) to generate QUALITATIVE insights.

**Navigation:**
```python
ws_summary['A1'] = "← Back"
ws_summary['A1'].hyperlink = "#Dashboard!A1"
```

**Header (rows 2-4):**
```python
ws_summary.merge_cells('B2:H2')
ws_summary['B2'] = "EXECUTIVE SUMMARY"
# Large font, bold, dark color
ws_summary.merge_cells('B3:H3')
ws_summary['B3'] = "Key findings and recommendations from the analysis"
# Italic, gray
```

**Content sections — required pattern:**
Each section has a colored header and text bullets:

```python
from openpyxl.styles import Font, PatternFill, Alignment

section_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
section_font = Font(bold=True, color="FFFFFF", size=12)
text_font = Font(size=11, color="333333")
text_align = Alignment(wrap_text=True, vertical="top")

row = 6
sections = [
    ("KEY FINDINGS", [
        # 3-5 bullets interpreting the data
        # E.g.: "Segment X accounts for 60% of revenue, indicating high dependency"
    ]),
    ("CONCENTRATION & RISKS", [
        # Which categories dominate? Where is there dangerous concentration?
        # Top/bottom performers and why it matters
    ]),
    ("TRENDS & PATTERNS", [
        # Patterns in data distribution
        # Correlations between columns if any
    ]),
    ("ANOMALIES", [
        # Outliers or data points that warrant investigation
    ]),
    ("RECOMMENDATIONS", [
        # 2-3 concrete actions based on the analysis
    ]),
]

for title, bullets in sections:
    ws_summary.merge_cells(f'B{row}:H{row}')
    ws_summary[f'B{row}'] = title
    ws_summary[f'B{row}'].font = section_font
    ws_summary[f'B{row}'].fill = section_fill
    row += 1
    for bullet in bullets:
        ws_summary.merge_cells(f'B{row}:H{row}')
        ws_summary[f'B{row}'] = f"  •  {bullet}"
        ws_summary[f'B{row}'].font = text_font
        ws_summary[f'B{row}'].alignment = text_align
        ws_summary.row_dimensions[row].height = 30
        row += 1
    row += 1  # Empty row between sections

ws_summary.column_dimensions['B'].width = 80
```

**CRITICAL RULES for content:**
- INTERPRET, don't describe. Bad: "Total sales are $X". Good: "The business shows high dependency on segment X, which generates 65% of revenue"
- COMPARE across categories. Bad: "Category A has 100 sales". Good: "Category A outperforms B by 3x in volume but with 40% lower margins"
- BE SPECIFIC with data. Use percentages and proportions from the pandas analysis in step 1
- MAXIMUM 5 bullets per section, MINIMUM 3. Brevity = clarity
- USE professional executive tone
- FORBIDDEN: copying raw numbers without interpretation

## 6. ANALYSIS SHEETS - REQUIRED PATTERN

Each analysis sheet MUST follow this exact pattern:

```python
# 1. Get unique categories (ONLY to know which rows to create)
categories = df['CategoricalColumn'].unique().tolist()

# 2. Build structure with FORMULAS (NOT values)
ws_analysis['A1'] = "← Back"
ws_analysis['A1'].hyperlink = "#Dashboard!A1"

ws_analysis['A3'] = "Category"
ws_analysis['B3'] = "Total"
ws_analysis['C3'] = "Count"
ws_analysis['D3'] = "Average"

for i, cat in enumerate(categories, start=4):
    ws_analysis[f'A{i}'] = cat  # Only the category name
    # FORMULAS referencing Data - NEVER computed values
    ws_analysis[f'B{i}'] = f'=SUMIF(Data!A:A,A{i},Data!D:D)'
    ws_analysis[f'C{i}'] = f'=COUNTIF(Data!A:A,A{i})'
    ws_analysis[f'D{i}'] = f'=IFERROR(AVERAGEIF(Data!A:A,A{i},Data!D:D),0)'

# 3. Totals row with FORMULAS (define ALL columns)
last_row = 3 + len(categories) + 1
ws_analysis[f'A{last_row}'] = "TOTAL"
ws_analysis[f'B{last_row}'] = f'=SUM(B4:B{last_row-1})'
ws_analysis[f'C{last_row}'] = f'=SUM(C4:C{last_row-1})'
ws_analysis[f'D{last_row}'] = f'=IFERROR(B{last_row}/C{last_row},0)'  # Weighted average
# For % of total: =IFERROR(B{last_row}/B{last_row},0) or simply 1
# IMPORTANT: define a formula for EVERY column in the TOTAL row, don't leave empty cells
```

**CHART on each analysis sheet:**
Each sheet MUST include a bar chart next to the table:
```python
from openpyxl.chart import BarChart, Reference

chart = BarChart()
chart.type = "col"
chart.title = "Descriptive Title"
chart.y_axis.title = "Y Axis"
chart.x_axis.title = "Category"
chart.style = 10

# Data: main numeric column (without TOTAL row)
data_ref = Reference(ws_analysis, min_col=2, min_row=3, max_row=last_row-1)
cats_ref = Reference(ws_analysis, min_col=1, min_row=4, max_row=last_row-1)
chart.add_data(data_ref, titles_from_data=True)
chart.set_categories(cats_ref)
chart.shape = 4

# Position to the right of the table
chart.width = 18
chart.height = 12
ws_analysis.add_chart(chart, "G3")
```
- Choose the most relevant numeric column for the chart
- Use descriptive titles

**FORBIDDEN in analysis sheets:**
```python
# ❌ NEVER do this
result = df.groupby('Cat')['Sales'].sum()
ws['B4'] = result['Electronics']  # FORBIDDEN - hardcoded value

# ❌ NEVER do this
total = df['Sales'].sum()
ws['B10'] = total  # FORBIDDEN
```

## 7. BEFORE SAVING - Verify

- [ ] Sheet names ≤31 chars, no forbidden characters
- [ ] No overlapping merged cells
- [ ] Hyperlinks quoted if spaces present
- [ ] Formulas with balanced parentheses
- [ ] EVERY number has a formula (starts with '=')
- [ ] Summary sheet has at least 3 bullets per section
- [ ] Summary does NOT contain formulas (only interpretive text)

## 8. TAB COLORS

Assign distinct colors to each tab for visual navigation:
```python
ws_dash.sheet_properties.tabColor = "C0392B"      # Dark red - Dashboard
ws_data.sheet_properties.tabColor = "F39C12"       # Orange - Data
ws_summary.sheet_properties.tabColor = "16A085"    # Teal - Summary
ws_seg.sheet_properties.tabColor = "27AE60"        # Green - Analysis 1
ws_country.sheet_properties.tabColor = "2980B9"    # Blue - Analysis 2
ws_trend.sheet_properties.tabColor = "8E44AD"      # Purple - Analysis 3
# Use hex colors without '#', one distinct color per sheet
```

## 9. SAVE

```python
wb.save('enhanced.xlsx')
```

Execute the entire process now.""".replace(
    "input.xlsx", SANDBOX_INPUT
).replace(
    "enhanced.xlsx", SANDBOX_OUTPUT
)
