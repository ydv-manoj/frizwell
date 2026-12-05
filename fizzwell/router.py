"""Pre-flight router: gemini-decision-1 (Gemini Decisions API) classifies the question.

It returns calibrated probabilities in ~200 ms. The result is a HINT for the main
agent (what kind of question, whether a premise needs checking, whether it needs
data finer than campaign level). It never blocks or answers a question itself.
"""
import os

from google import genai

DECISION_MODEL = "gemini-decision-1"

QUESTIONS = {
    "question_type": {
        "type": "choice",
        "instructions": "What kind of e-commerce performance question is this?",
        "criteria": {
            "metric_lookup": "Asks for a number or comparison of a defined metric.",
            "why_diagnosis": "Asks why something changed or what is driving a movement.",
            "recommendation": "Asks what to do, e.g. move budget or set a target.",
            "other": "Anything else.",
        },
    },
    "asserts_claim": {
        "type": "noul",
        "instructions": "Does the question state a figure, trend or claim as fact "
                        "(e.g. 'went from X to Y', 'collapsed', 'hit target') that should be "
                        "checked against data before being explained?",
    },
    "needs_sub_campaign_data": {
        "type": "noul",
        "instructions": "Does answering need data finer than campaign-by-day level, such as "
                        "individual ads, ad creatives, keywords or audiences?",
    },
}


def route(question: str) -> dict:
    """Optional: skipped (not an error) when there is no GEMINI_API_KEY."""
    if not os.environ.get("GEMINI_API_KEY"):
        return {"skipped": "no GEMINI_API_KEY"}
    client = genai.Client(http_options={"api_version": "v1beta",
                                        "retry_options": {"attempts": 1}})
    res = client.decisions.create(model=DECISION_MODEL, input=question, questions=QUESTIONS)
    a = res.answers or {}
    qt = a.get("question_type")
    return {
        "question_type": getattr(qt, "choice", None),
        "question_type_confidence": round(getattr(qt, "confidence", 0.0), 2),
        "p_asserts_claim": round(getattr(a.get("asserts_claim"), "noul", 0.0), 2),
        "p_needs_sub_campaign_data": round(
            getattr(a.get("needs_sub_campaign_data"), "noul", 0.0), 2),
    }
