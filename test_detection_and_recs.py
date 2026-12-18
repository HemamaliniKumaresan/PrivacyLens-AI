import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.detection.pii_detector import (
    detect, redact, verhoeff_valid, verhoeff_generate_check_digit, luhn_valid)
from src.core.risk_engine import HybridRiskEngine
from src.core.recommender import recommend
from src.utils.schema import Scenario


def make_aadhaar(prefix="23412341234"):
    return prefix + verhoeff_generate_check_digit(prefix)


def kinds(text):
    return {f.kind for f in detect(text)}


def test_valid_aadhaar_detected_invalid_rejected():
    good = make_aadhaar()
    assert verhoeff_valid(good)
    assert "aadhaar" in kinds(f"id {good}")
    bad = good[:-1] + str((int(good[-1]) + 1) % 10)
    assert "aadhaar" not in kinds(f"id {bad}")


def test_pan_format_and_holder_code():
    assert "pan" in kinds("PAN ABCPE1234F")
    assert "pan" not in kinds("PAN ABCXE1234F")   # invalid holder-type letter


def test_card_uses_luhn():
    assert luhn_valid("4111111111111111")
    assert "card" in kinds("4111 1111 1111 1111")
    assert "card" not in kinds("4111 1111 1111 1112")


def test_phone_email_and_no_overlap_with_aadhaar():
    a = make_aadhaar()
    k = kinds(f"{a} call +91 9876543210 mail x@y.in")
    assert {"aadhaar", "phone", "email"} <= k
    assert [f.kind for f in detect(a)].count("phone") == 0


def test_masking_and_redaction_hide_raw_values():
    a = make_aadhaar()
    text = f"Aadhaar {a}"
    f = detect(text)
    assert all(a not in x.masked for x in f)
    assert a not in redact(text, f)


def test_recommender_reduces_risk_and_ranks():
    engine = HybridRiskEngine()
    s = Scenario("Aadhaar / National ID", "Third-Party Data Broker", "Marketing / Advertising",
                 "Unknown Jurisdiction", "Indefinite / Not Specified", "No consent obtained")
    rec = recommend(engine, s)
    assert rec["steps"] and rec["combined"]
    reductions = [r["reduction"] for r in rec["steps"]]
    assert reductions == sorted(reductions, reverse=True)
    assert rec["combined"]["new_score"] < rec["base_score"]
    assert rec["static_advice"]


def test_recommender_quiet_when_already_safe():
    engine = HybridRiskEngine()
    s = Scenario("Name", "Government Agency", "Service Delivery", "Within India",
                 "< 30 days", "Explicit informed consent given")
    assert recommend(engine, s)["steps"] == []


def test_mask_fully_hides_value_when_keep_is_zero():
    from src.detection.pii_detector import _mask
    assert _mask("12/05/2003", keep=0) == "*" * len("12/05/2003")
    assert "12/05/2003" not in _mask("12/05/2003", keep=0)


def test_extended_detectors_mask_dob_and_address():
    from src.detection.pii_detector import detect_extended
    text = "DOB: 12/05/2003. Address line, Chennai 600028."
    _, heur = detect_extended(text)
    masked_values = [f.masked for f in heur]
    assert not any("12/05/2003" in m or "600028" in m for m in masked_values)
