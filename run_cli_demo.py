"""
run_cli_demo.py
Non-UI smoke test: runs one scenario through the hybrid engine and prints
the result. Useful for quickly checking the pipeline works in VS Code
before launching the full Streamlit app.

Run:  python run_cli_demo.py
"""
from src.utils.schema import Scenario
from src.core.risk_engine import HybridRiskEngine

if __name__ == "__main__":
    scenario = Scenario(
        data_type="Health / Medical Records",
        recipient_type="Advertising / Marketing Company",
        purpose="Marketing / Advertising",
        location="Other Country (no adequacy)",
        retention_period="Indefinite / Not Specified",
        consent_status="Implied consent only",
    )
    engine = HybridRiskEngine()
    result = engine.assess(scenario)

    print(f"Risk Level : {result['risk_level']}")
    print(f"Final Score: {result['final_score']}/100")
    print(f"ML Score   : {result['ml_score']}/100  (predicted: {result['ml_predicted_label']})")
    print(f"Rule Score : {result['rule_score']}/100")
    print("\nExplanation:")
    for line in result["explanation"]:
        print(" ", line)
