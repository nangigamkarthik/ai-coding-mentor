from ai.agents.specialist import SpecialistAgent


class SecurityAgent(SpecialistAgent):
    category = "SECURITY"
    focus = (
        "Use Bandit findings and AST signals to explain defensive fixes. "
        "Describe safer APIs and mitigations. Omit attack payloads and reproduction instructions."
    )
