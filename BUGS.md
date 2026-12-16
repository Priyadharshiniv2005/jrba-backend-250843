# BUGS.md - Kalvi Reading Room loan rules

AI assistance disclosure: This document was drafted with AI assistance based on the current git diff -- loans.py (HEAD vs working tree) and the provided tests/spec. It does not invent debugging history. Items marked **[Student to confirm]** require the student's own verification/wording.

| Bug # | Function | What goes wrong | Cause in the code | Fix | How I found it |
|---|---|---|---|---|---|
| 1 | due_date | Due date is 1 day earlier than expected (13-day offset instead of 14). | 	imedelta(days=LOAN_DAYS - 1) subtracts 1 day from the 14-day loan period. | Use 	imedelta(days=LOAN_DAYS). | Identified by comparing code to the loan-rule spec/tests (e.g. due_date("2026-12-01") expects 2026-12-15). **[Student to confirm discovery steps]** |
| 2 | days_late | Late-day count is reversed (late returns can become 0/negative logic and early returns can look late). | late = (due - returned).days subtracts in the wrong direction. | Compute late = (returned - due).days. | Identified by reviewing code against tests/spec for late/early/on-time returns. **[Student to confirm discovery steps]** |
| 3 | calculate_fine | Fine cap is applied using the wrong value; fines over the cap are not limited to MAX_FINE (e.g. large lateness returns days*2 instead of 100). | Condition checks if late > MAX_FINE: but should cap by fine amount; it compares days to rupees. | Check if fine > MAX_FINE: then set ine = MAX_FINE. | Identified by reviewing code against the max-fine test/spec (calculate_fine("2026-09-01", "2026-11-01") == 100). **[Student to confirm discovery steps]** |
| 4 | can_borrow | Member with exactly 3 active loans is allowed to borrow another (limit off by one). | Uses ctive_loans <= MAX_ACTIVE_LOANS, which permits borrowing when already at the limit. | Use ctive_loans < MAX_ACTIVE_LOANS. | Identified by reviewing code against borrowing-limit test/spec (can_borrow(3) should be False). **[Student to confirm discovery steps]** |
| 5 | is_overdue | Overdue check can fail/behave incorrectly because it compares a date object to a string. | date.fromisoformat(today) > due_on compares parsed date to due_on string. | Parse both sides: date.fromisoformat(today) > date.fromisoformat(due_on). | Identified by code inspection against the overdue tests/spec; date/string comparison is unsafe. **[Student to confirm discovery steps]** |
| 6 | member_summary | Summary crashes with KeyError when totaling fines. | Code reads loan["fines"] but the loan record key is ine (singular). | Use loan["fine"]. | Identified by reviewing code against the member_summary test/spec and loan record shape. **[Student to confirm discovery steps]** |

## Notes
- The six fixes above are visible in the working-tree changes to loans.py (not committed by this documentation step).
- No debugging history was invented; confirm the actual discovery/debugging steps before submission.
