"""Synthetic fault cases. Amounts are in minor units (GHS 100.00 = 10000)"""
def case1_clean_one_day_gap():
    veris = {
        "ref": "TX-88421",
        "event_date": "2027-01-04", ## Monday
        "event_time": "23:58",
        "gross": 10000,
        "fee": 150
    }
    operator_tx = {
        "ref": "TX-88421",
        "settle_date": "2027-01-05",  # Tuesday
        "gross": 10000,
        "fee": 150,
    }
    
    expected = "CLEARED_TIMING_DRIFT"
    return veris, operator_tx, expected