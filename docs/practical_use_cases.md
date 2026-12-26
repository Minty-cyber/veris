# Practical use cases

Amounts are shown in GHS for readability. Stored internally in minor units (GHS 100.00 = 10000).

| # | Case | Our record | Operator record | Expected verdict | Expected action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Clean, one-day gap | TX-88421, Mon 23:58, 100.00, fee 1.50 | TX-88421, Tue, 100.00, fee 1.50 | Matched (cut-off drift) | Clear automatically |
| 2 | Duplicate callback | TX-88421 twice | TX-88421 once | Duplicate retry | Keep one, flag the second |
| 3 | Fee looked up by txn date | TX-88421, Mon, fee 1.50 | Fee 1.50 | Matched | Clear |
| 4 | Fee genuinely wrong | TX-90155, fee 1.50 expected | Fee 1.80 | Fee mismatch (0.30) | Hold for review |
| 5 | Money with no record | None | TX-99013, Tue, 50.00 | Unmatched external | Suspense; orphan timeout after window; posting needs sign-off |
| 6 | Record with no money | TX-77160, Mon, 200.00 | None | Open, not yet due | Wait; orphan timeout after window; escalate |
| 7 | Late settlement file | Monday record, Tue close shows open | Monday file arrives Wed | Matched on arrival | Re-match event date; do not change closed Tue report; record restatement |

Window length for cases 5, 6, and 7 is set per rail. Placeholder: N days.
Every money-moving action (adjustment, reversal, posting) requires human sign-off.
