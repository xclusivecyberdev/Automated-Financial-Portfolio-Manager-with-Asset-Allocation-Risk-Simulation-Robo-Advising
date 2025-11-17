"""
Risk assessment endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List

router = APIRouter()


class RiskQuestionnaireResponse(BaseModel):
    responses: Dict[str, any]


class RiskProfileResponse(BaseModel):
    risk_score: int
    risk_profile: str
    recommended_allocation: Dict[str, float]
    description: str


@router.get("/questionnaire")
async def get_risk_questionnaire():
    """
    Get risk assessment questionnaire

    Returns a comprehensive questionnaire to determine user risk profile.
    """
    return {
        "questions": [
            {
                "id": "q1",
                "question": "What is your investment time horizon?",
                "type": "single_choice",
                "options": [
                    {"value": "short", "label": "Less than 3 years", "score": 1},
                    {"value": "medium", "label": "3-10 years", "score": 3},
                    {"value": "long", "label": "More than 10 years", "score": 5},
                ],
            },
            {
                "id": "q2",
                "question": "How would you react if your portfolio lost 20% in a month?",
                "type": "single_choice",
                "options": [
                    {"value": "panic_sell", "label": "Sell everything immediately", "score": 1},
                    {"value": "concerned", "label": "Be concerned but hold", "score": 3},
                    {"value": "buy_more", "label": "Buy more at lower prices", "score": 5},
                ],
            },
            {
                "id": "q3",
                "question": "What percentage of your total wealth is this portfolio?",
                "type": "single_choice",
                "options": [
                    {"value": "high", "label": "More than 50%", "score": 1},
                    {"value": "medium", "label": "25-50%", "score": 3},
                    {"value": "low", "label": "Less than 25%", "score": 5},
                ],
            },
            {
                "id": "q4",
                "question": "What is your primary investment goal?",
                "type": "single_choice",
                "options": [
                    {"value": "capital_preservation", "label": "Preserve capital", "score": 1},
                    {"value": "income", "label": "Generate income", "score": 2},
                    {"value": "growth", "label": "Long-term growth", "score": 4},
                    {"value": "aggressive_growth", "label": "Maximum growth", "score": 5},
                ],
            },
            {
                "id": "q5",
                "question": "What is your investment experience?",
                "type": "single_choice",
                "options": [
                    {"value": "none", "label": "None", "score": 1},
                    {"value": "limited", "label": "Limited (1-3 years)", "score": 2},
                    {"value": "moderate", "label": "Moderate (3-10 years)", "score": 3},
                    {"value": "extensive", "label": "Extensive (10+ years)", "score": 4},
                ],
            },
        ]
    }


@router.post("/submit", response_model=RiskProfileResponse)
async def submit_risk_assessment(responses: RiskQuestionnaireResponse):
    """
    Submit risk assessment and get risk profile

    Calculates risk score and recommends asset allocation.
    """
    # Calculate risk score (mock implementation)
    total_score = sum(
        resp.get("score", 3) for resp in responses.responses.values()
    )

    # Determine risk profile
    if total_score <= 8:
        risk_profile = "conservative"
        recommended_allocation = {
            "stocks": 0.30,
            "bonds": 0.50,
            "cash": 0.15,
            "alternatives": 0.05,
        }
        description = "Focus on capital preservation with lower volatility"
    elif total_score <= 15:
        risk_profile = "balanced"
        recommended_allocation = {
            "stocks": 0.50,
            "bonds": 0.35,
            "cash": 0.10,
            "alternatives": 0.05,
        }
        description = "Balanced approach between growth and stability"
    else:
        risk_profile = "aggressive"
        recommended_allocation = {
            "stocks": 0.70,
            "bonds": 0.15,
            "cash": 0.05,
            "alternatives": 0.10,
        }
        description = "Focus on maximum growth with higher volatility tolerance"

    return {
        "risk_score": total_score,
        "risk_profile": risk_profile,
        "recommended_allocation": recommended_allocation,
        "description": description,
    }
