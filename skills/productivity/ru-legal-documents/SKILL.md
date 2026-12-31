---
name: ru-legal-documents
description: "Use when redrafting Russian contracts, acts, agreements."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [documents, legal, contracts, russian, docx]
---

## When to Use

The owner forwards a Russian contract, act or agreement they were sent and calls it unacceptable, or
asks to redact/renew a business document they are a party to (ИП, ООО). Not for translating or
summarising a contract, and not for disputes already in court.

# Redrafting Russian business documents

For a document the owner was sent and finds unacceptable (договор аренды, акт, соглашение, протокол).
The deliverable is a corrected redaction they can sign or send back — plus a short passport of what
changed and what still needs the counterparty's agreement.

## Procedure

1. **Read the original in full before editing.** Legacy `.doc` on this host: `cc-docx` →
   `scripts/extract_doc.py file.doc -o out.txt` (no LibreOffice needed). `.docx`: read paragraphs with
   `python-docx`. Never work from the filename or a summary.
2. **Extract the hard facts into a list**: parties + requisites (ИНН/КПП/ОГРНИП/адреса/счета), object
   and address, area, term and dates, money amounts (digits and words), deposits, penalties, contact.
   Everything you are not given stays a blank (`____________`), never an invented number.
3. **Hunt contradictions and typos first.** Stated term vs end date, sum in digits vs words, gender
   agreement for an ИП (`именуемая`/`действующая`), clause numbering gaps, references to clauses that
   do not exist. These are the cheapest wins and they make the redaction look professional.
4. **Sort the clauses into three buckets**: (a) unenforceable/illegal under RF law — delete and replace
   with a lawful mechanism; (b) one-sided and excessive — rebalance to market standard; (c) missing
   protections — add. See `references/lease-agreement-ru.md` for the lease-specific table.
5. **Rewrite the whole document cleanly**, continuous numbering (1.1, 1.2 …), no "as amended"
   layers. Keep the counterparty's structure and requisites block; keep their numbering style so a
   side-by-side reading is possible.
6. **Add what the original omitted**: annexes (акт приёма-передачи), notice procedure, dispute venue,
   copies count, party-to-party document exchange.
7. **Build the file as `.docx`** (python-docx on this host — see `cc-docx`), requisites as a two-column
   table, annex on its own page. Verify by reading the paragraphs back and asserting key clauses exist.
8. **Deliver** per the owner's convention: the file in chat + a short passport in the reply:
   bullets of «было → стало», and a separate list «что проверить/согласовать до подписания»
   (missing ОГРН, open numbers, realistic access hours).

## Pitfalls

- **A term of one year or more requires state registration** (Росреестр) for real-estate lease in RF;
  11 months is the standard way to avoid it. So "11 месяцев … до <дата через два года>" is not a
  typo to pass over — pick the term the owner wants, say which one, and note the consequence.
- **Unenforceable clauses are worth deleting, not softening**: out-of-court confiscation of the
  tenant's property, "бесспорное взыскание", automatic termination on late payment, unilateral rent
  increase — replace with notice + court. Keep the reasoning one line in the passport.
- **Penalty sanity**: 0,5 % per day is ~182 % a year — rebalance to 0,1 % per day with a cap
  (10 % of the overdue amount is the usual ceiling) and mirror it for the other side.
- **Don't just rewrite — state the alternative.** Offer to produce a «Протокол разногласий» against
  the counterparty's own template in case they refuse the redaction; that is what the passport's last
  line should say.
- **The owner's memory of the document is not the document.** Names, amounts and terms come from the
  file; ask only about what the file cannot tell (which term they want, real access hours).
