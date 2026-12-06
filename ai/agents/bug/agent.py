from ai.agents.specialist import SpecialistAgent


class BugAgent(SpecialistAgent):
    category = "BUG"
    focus = "Find correctness issues supported by code structure and concrete source lines."
