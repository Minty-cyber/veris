from datetime import date


def clear_pair(veris: dict, operator_tx: dict) -> str:
    if veris["ref"] != operator_tx["ref"]:
        return "UNMATCHED"
    if veris["gross"] != operator_tx["gross"]:
        return "AMOUNT_MISMATCH"
    if veris["fee"] != operator_tx["fee"]:
        return "FEE_MISMATCH"
    
    gap_days = (
        date.fromisoformat(operator_tx["settle_date"])
        - date.fromisoformat(veris["event_date"])
    ).days
    if gap_days == 0:
        return "AUTO_CLEARED"
    if gap_days == 1:
        return "CLEARED_TIMING_DRIFT"
    return "DATE_MISMATCH"