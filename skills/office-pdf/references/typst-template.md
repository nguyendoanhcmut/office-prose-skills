# High-Polish Typst Template for Executive Reports and Invoices

When creating a PDF with `pdf_tool.py create --input`, use this Typst styling baseline for clean typography, navy header tables, and numbered footers:

```powershell
@'
#set page(
  paper: "a4",
  margin: (x: 2.2cm, y: 2.5cm),
  header: align(right, text(size: 8.5pt, fill: rgb("#64748B"))[Executive Report]),
  footer: context [
    #line(length: 100%, stroke: 0.5pt + rgb("#CBD5E1"))
    #v(4pt)
    #grid(
      columns: (1fr, 1fr),
      text(size: 8.5pt, fill: rgb("#64748B"))[Confidential],
      align(right, text(size: 8.5pt, fill: rgb("#64748B"))[Page #counter(page).display("1 of 1", both: true)])
    )
  ]
)
#set text(font: ("Segoe UI", "Calibri", "Arial"), size: 10.5pt, fill: rgb("#0F172A"))
#set par(justify: true, leading: 0.65em)
#show heading.where(level: 1): it => block(below: 1em, text(size: 18pt, weight: "bold", fill: rgb("#1E3A8A"))[#it.body])
#show heading.where(level: 2): it => block(above: 1.4em, below: 0.7em, text(size: 13pt, weight: "bold", fill: rgb("#1E293B"))[#it.body])

= Quarterly Infrastructure Audit

== Executive Summary
All regional clusters passed availability and latency targets during Q3.

#table(
  columns: (2fr, 1fr, 1fr, 1fr),
  inset: (x: 10pt, y: 8pt),
  stroke: 0.5pt + rgb("#CBD5E1"),
  align: (left, right, right, center),
  fill: (_, y) => if y == 0 { rgb("#1E3A8A") } else if calc.odd(y) { rgb("#F8FAFC") } else { white },
  text(fill: white, weight: "bold")[Service],
  text(fill: white, weight: "bold")[P99 Latency],
  text(fill: white, weight: "bold")[Uptime],
  text(fill: white, weight: "bold")[Status],
  [Auth Gateway], [18 ms], [99.99%], [PASS],
  [Payment Ledger], [42 ms], [99.98%], [PASS],
)
'@ | Set-Content -Encoding UTF8 "audit_report.typ"

python "~/.gemini/config/skills/office-pdf\scripts\pdf_tool.py" create --output "audit_report.pdf" --input "audit_report.typ"
```
