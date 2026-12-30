# Input contract and interpretation

UTF-8 comma-separated text with a header or one XLSX worksheet, maximum 4,000,000 bytes, 10,000 data rows and 100 characters per value. No formulas, error cells, embedded binaries or extra columns. Expanded Excel limit 16 MB and 100 ZIP members. Use trusted office exports, never enable macros. Header order is flexible.

|Column|Meaning|
|---|---|
|employee_id|Required opaque text. Format as text in Excel to preserve zeros.|
|date|Required local work date YYYY-MM-DD or Excel date.|
|check_in|Required column. Local HH:MM or Excel time, blank if unknown.|
|check_out|Same precision as check_in.|
|department|Optional label. Blank or absent becomes Unassigned.|

Trim whitespace. Employee IDs and department labels are case sensitive. Row numbers start at 2 and count logical records. Inclusive bounds apply before grouping. Unparseable dates are always reported. Missing IDs and invalid dates cannot form a group. Equal employee/date rows count once when identical, with repeat rows flagged. Different versions exclude the whole group.

Each retained employee/date contributes one day, including incomplete rows. A missing punch has its own finding. Malformed times and nonpositive durations exclude the row. Only complete pairs contribute integer wall-clock minutes. Divide summed minutes by 60 and round to two decimals for displayed hours. No breaks, daylight-saving adjustment, overnight shifts or multiple shifts. This is not payroll time. Weeks follow ISO week-year, months follow local calendar dates. Without a schedule there is no basis for finding wholly absent days, an attendance rate or performance conclusions.

JSON includes row-level findings and aggregate minutes. CSV gives grouped summaries. XLSX includes summary, department chart when groups exist, weekly and monthly rollups and a quality sheet. Spreadsheet labels with dangerous prefixes receive a leading apostrophe. Reports still require controlled access.
