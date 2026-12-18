import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from src.utils.schema import Scenario
from src.rules.policy_engine import PolicyEngine
from src.core.risk_engine import HybridRiskEngine


def make_scenario(**overrides):
    defaults = dict(
        data_type="Name",
        recipient_type="Government Agency",
        purpose="Legal Compliance",
        location="Within India",
        retention_period="< 30 days",
        consent_status="Explicit informed consent given",
    )
    defaults.update(overrides)
    return Scenario(**defaults)


def test_low_risk_scenario_scores_low_on_rules():
    engine = PolicyEngine()
    scenario = make_scenario()
    score, triggered = engine.evaluate(scenario)
    assert score < 20
    assert isinstance(triggered, list)


def test_high_risk_scenario_triggers_multiple_rules():
    engine = PolicyEngine()
    scenario = make_scenario(
        data_type="Health / Medical Records",
        recipient_type="Third-Party Data Broker",
        purpose="Marketing / Advertising",
        location="Unknown Jurisdiction",
        retention_period="Indefinite / Not Specified",
        consent_status="No consent obtained",
    )
    score, triggered = engine.evaluate(scenario)
    assert score >= 67
    assert len(triggered) >= 5


def test_hybrid_engine_returns_expected_keys():
    engine = HybridRiskEngine()
    scenario = make_scenario()
    result = engine.assess(scenario)
    for key in ["final_score", "risk_level", "ml_score", "rule_score", "explanation"]:
        assert key in result
    assert result["risk_level"] in ["Low", "Medium", "High"]


def test_hybrid_engine_orders_risk_correctly():
    engine = HybridRiskEngine()
    low = engine.assess(make_scenario())
    high = engine.assess(make_scenario(
        data_type="Health / Medical Records",
        recipient_type="Third-Party Data Broker",
        purpose="Marketing / Advertising",
        location="Unknown Jurisdiction",
        retention_period="Indefinite / Not Specified",
        consent_status="No consent obtained",
    ))
    assert high["final_score"] > low["final_score"]
