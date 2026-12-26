from src.generator import case1_clean_one_day_gap
from src.clearing import clear_pair

"""
Case 1: a payment on Monday, settled on Tuesday.

The customer paid late on Monday, after the operator's cut-off.
The operator put it in Tuesday's file. The reference, amount and
fee all match, so the system marks it as a timing difference and
clears it. No one needs to look at it.

Rule tested: the amounts are compared exactly, in whole numbers.
"""
def test_case_1_clears_as_cut_off_drift():
    veris, operator_tx, expected = case1_clean_one_day_gap()
    assert clear_pair(veris, operator_tx) == expected