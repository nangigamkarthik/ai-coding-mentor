from ai.agents.specialist import SpecialistAgent


class TestingAgent(SpecialistAgent):
    category = "TESTING"
    focus = (
        "Recommend boundary cases and test assertions for specific branches. "
        "Treat coverage outside this submitted file as unknown."
    )
