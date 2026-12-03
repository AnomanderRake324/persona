"""Versioned reflection rules over finalized possible-range positions."""

from dataclasses import dataclass

VERSION = "persona-profile-v2"
DOMAINS = "OCEAN"
DOMAIN_DEFINITIONS = {
    "O": ("Openness", "Interest in varied experiences, thoughts and perspectives."),
    "C": ("Conscientiousness", "Typical organization, follow-through and deliberation."),
    "E": ("Extraversion", "Typical social energy, activity and initiative."),
    "A": ("Agreeableness", "Typical orientation to cooperation and other people."),
    "N": ("Neuroticism", "Typical sensitivity to strain and negative emotion."),
}
FACETS = {
    "O1": ("Imagination", "Engagement with imagined scenes and ideas."),
    "O2": ("Artistic interests", "Interest in art and appreciation of aesthetic detail."),
    "O3": ("Emotionality", "Attention to feelings and some emotional experiences."),
    "O4": ("Adventurousness", "Preference for variety and unfamiliar experiences."),
    "O5": ("Intellect", "Interest in theoretical discussion and challenging ideas."),
    "O6": ("Liberalism", "Responses to statements about political and social conventions."),
    "C1": ("Self-efficacy", "Self-reported confidence in handling tasks."),
    "C2": ("Orderliness", "Preference for organization and keeping things in place."),
    "C3": ("Dutifulness", "Self-reported follow-through on obligations."),
    "C4": ("Achievement striving", "Effort directed toward meeting goals."),
    "C5": ("Self-discipline", "Tendency to begin tasks and work through distraction."),
    "C6": ("Cautiousness", "Deliberation before acting or speaking."),
    "E1": ("Friendliness", "Ease of approaching others and forming connections."),
    "E2": ("Gregariousness", "Preference for company and group settings."),
    "E3": ("Assertiveness", "Tendency to speak up or take the lead."),
    "E4": ("Activity level", "Typical pace and amount of activity."),
    "E5": ("Excitement seeking", "Interest in stimulating or novel activities."),
    "E6": ("Cheerfulness", "Tendency to report positive affect and enjoyment."),
    "A1": ("Trust", "Expectations about the intentions of other people."),
    "A2": ("Morality", "Responses to items about directness and interpersonal tactics."),
    "A3": ("Altruism", "Self-reported willingness to assist others."),
    "A4": ("Cooperation", "Typical tendency to avoid or engage in confrontation."),
    "A5": ("Modesty", "Typical emphasis placed on one's own standing or merits."),
    "A6": ("Sympathy", "Reported concern for the needs and hardship of others."),
    "N1": ("Anxiety", "Reported frequency of worry and apprehension."),
    "N2": ("Anger", "Reported frequency of irritation or anger."),
    "N3": ("Depression", "Reported experience of low mood in the questionnaire items."),
    "N4": ("Self-consciousness", "Discomfort in situations where one feels observed or evaluated."),
    "N5": ("Immoderation", "Reported difficulty resisting urges or impulses."),
    "N6": ("Vulnerability", "Reported reactions to pressure and feeling overwhelmed."),
}


@dataclass(frozen=True)
class Rule:
    id: str
    first: str
    second: str
    reflection: str
    question: str


RULES = (
    Rule(
        "ideas-order",
        "O4",
        "C2",
        "Consider whether you like to explore ideas within a structured routine.",
        "When does a plan make it easier to try something unfamiliar?",
    ),
    Rule(
        "voice-company",
        "E3",
        "E2",
        "Consider whether speaking up and seeking company depend on different settings.",
        "Where do you speak up comfortably, and where do you prefer to listen?",
    ),
    Rule(
        "cooperation-voice",
        "A4",
        "E3",
        "Consider how direct expression and navigating disagreement can differ by relationship.",
        "What helps you express a different view constructively?",
    ),
    Rule(
        "goals-order",
        "C4",
        "C2",
        "Consider whether effort toward goals and a preference for order vary across tasks.",
        "Which kinds of structure help when a task matters to you?",
    ),
    Rule(
        "imagination-debate",
        "O1",
        "O5",
        "Consider whether imaginative activities and analytical discussion appeal in different ways.",
        "When do you prefer imagining possibilities, and when do you prefer discussing ideas?",
    ),
    Rule(
        "company-cheer",
        "E2",
        "E6",
        "Consider whether enjoyment depends on being with a group or on other features of a situation.",
        "Which settings tend to feel enjoyable for you?",
    ),
    Rule(
        "openness-extraversion",
        "O",
        "E",
        "Consider whether curiosity and social engagement come forward in different contexts.",
        "When do you prefer exploring alone or in company?",
    ),
    Rule(
        "worry-cooperation",
        "N1",
        "A4",
        "Consider whether the degree of worry and how you handle disagreement vary across settings.",
        "What conditions make it easier to discuss a concern?",
    ),
)


def build_interpretation(result: dict) -> dict:
    values = {
        code: float(scale["normalized_scale_score"])
        for group in ("domains", "facets")
        for code, scale in result[group].items()
        if scale.get("normalized_scale_score") is not None
    }
    order = sorted((key for key in DOMAINS if key in values), key=lambda key: (-values[key], key))
    ranks = sorted({values[key] for key in order}, reverse=True)
    tier = {values[key] for key in order if values[key] in ranks[:2]} if len(ranks) > 1 else set()
    prominent = [{"code": key, "position": values[key]} for key in order if values[key] in tier]
    patterns = []
    for rule in RULES:
        if rule.first not in values or rule.second not in values:
            continue
        first, second = values[rule.first], values[rule.second]
        if abs(first - second) < 25 or min(first, second) > 45 or max(first, second) < 55:
            continue
        patterns.append(
            {
                "id": rule.id,
                "evidence": [
                    {"code": rule.first, "position": first},
                    {"code": rule.second, "position": second},
                ],
                "reflection": rule.reflection,
                "question": rule.question,
            }
        )
    return {
        "version": VERSION,
        "relative_profile": prominent,
        "domains": {k: {"label": v[0], "definition": v[1]} for k, v in DOMAIN_DEFINITIONS.items()},
        "facets": {k: {"label": v[0], "definition": v[1]} for k, v in FACETS.items()},
        "patterns": patterns,
        "archetype": "unclassified",
    }
