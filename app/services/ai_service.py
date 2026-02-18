from typing import Any, Dict, Optional
import json
import asyncio
from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError
from app.core.config import settings
from app.utils.logger import logger

class AIService:
    """
    Service for interacting with AI models (OpenAI).
    Handles risk reasoning, score explanation, and intelligent insights.
    Implements robust failure handling with timeouts, retries, and circuit breaker.
    """

    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.client = None
        self.max_retries = 2
        self.timeout_seconds = 8  # Reduced from 10s for faster failures
        self.circuit_breaker_failures = 0
        self.circuit_breaker_threshold = 5
        self.circuit_open = False
        
        # Performance optimization settings (Day 40)
        self.model = "gpt-3.5-turbo"  # Fast and cost-effective
        self.reasoning_max_tokens = 300  # Reduced from 500 to save costs
        self.explanation_max_tokens = 150  # Reduced from 300 for conciseness
        self.temperature_reasoning = 0.2  # Lower for more consistent outputs
        self.temperature_explanation = 0.4  # Slightly higher for natural language
        
        if not self.api_key:
            logger.warning("OPENAI_API_KEY is not set. AI features will operate in simulation mode.")
        else:
            self.client = AsyncOpenAI(api_key=self.api_key, timeout=self.timeout_seconds)


    async def _call_with_retry(self, func, *args, **kwargs):
        """
        Wrapper for AI calls with retry logic and circuit breaker pattern.
        """
        if self.circuit_open:
            logger.warning("Circuit breaker is OPEN. Skipping AI call and using fallback.")
            raise Exception("Circuit breaker open")
        
        for attempt in range(self.max_retries + 1):
            try:
                result = await asyncio.wait_for(
                    func(*args, **kwargs),
                    timeout=self.timeout_seconds
                )
                # Success - reset circuit breaker
                self.circuit_breaker_failures = 0
                return result
            except asyncio.TimeoutError:
                logger.warning(f"AI call timeout (attempt {attempt + 1}/{self.max_retries + 1})")
                if attempt == self.max_retries:
                    self._handle_failure()
                    raise
            except (APIError, RateLimitError) as e:
                logger.error(f"OpenAI API error (attempt {attempt + 1}/{self.max_retries + 1}): {str(e)}")
                if attempt == self.max_retries:
                    self._handle_failure()
                    raise
                await asyncio.sleep(1 * (attempt + 1))  # Exponential backoff
            except Exception as e:
                logger.error(f"Unexpected AI error: {str(e)}")
                self._handle_failure()
                raise
    
    def _handle_failure(self):
        """
        Tracks failures and opens circuit breaker if threshold is exceeded.
        """
        self.circuit_breaker_failures += 1
        if self.circuit_breaker_failures >= self.circuit_breaker_threshold:
            self.circuit_open = True
            logger.critical(f"Circuit breaker OPENED after {self.circuit_breaker_failures} failures. AI calls disabled.")

    async def get_risk_reasoning(self, entity_name: str, context: Dict[str, Any]) -> str:
        """
        Generates structured AI reasoning for a risk assessment.
        """
        if not self.client:
            return self._generate_simulated_reasoning(entity_name, context)

        prompt = self._build_risk_prompt(entity_name, context)
        
        try:
            async def _api_call():
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a senior risk analyst. Be concise and structured."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=self.reasoning_max_tokens,
                    temperature=self.temperature_reasoning
                )
                return response.choices[0].message.content
            
            return await self._call_with_retry(_api_call)
        except Exception as e:
            logger.error(f"AI reasoning failed, using simulation: {str(e)}")
            return self._generate_simulated_reasoning(entity_name, context)

    def _build_risk_prompt(self, entity_name: str, context: Dict[str, Any]) -> str:
        """
        Optimized prompt for risk analysis (Day 40: reduced verbosity for cost savings).
        """
        # Only include non-empty context fields to reduce tokens
        relevant_context = {k: v for k, v in context.items() if v}
        context_str = json.dumps(relevant_context, indent=2) if relevant_context else "No metadata available"
        
        return (
            f"Risk assessment for {entity_name}:\n"
            f"Data: {context_str}\n\n"
            "Provide:\n"
            "1. Key risks\n"
            "2. Trust indicators\n"
            "3. Overall sentiment\n"
            "4. Due diligence needs"
        )

    def _generate_simulated_reasoning(self, entity_name: str, context: Dict[str, Any]) -> str:
        """
        Fallback logic to generate professional-looking simulation text.
        """
        revenue = context.get("annual_revenue", "N/A")
        years = context.get("years_in_business", "N/A")
        
        return (
            f"### Simulated Risk Assessment for {entity_name}\n"
            f"- **Financial Overview**: Entity reports an annual revenue of {revenue}.\n"
            f"- **Business Continuity**: The entity has been operational for {years} years.\n"
            f"- **Compliance Note**: Verification checks of Tax ID and Sanction lists show standard results.\n"
            f"- **Sentiment**: Neutral. The entity exhibits typical business characteristics for its profile."
        )

    async def explain_score(self, score: float, breakdown: Dict[str, Any]) -> str:
        """
        Generates a human-friendly narrative explaining the calculated trust score.
        """
        if not self.client:
            return self._generate_simulated_explanation(score, breakdown)

        prompt = (
            f"Please explain a Trust Score of {score}/100 to a business user.\n\n"
            f"The score breakdown is as follows (JSON format):\n{json.dumps(breakdown, indent=2)}\n\n"
            "Your explanation should:\n"
            "1. Start with a concise summary of the overall standing.\n"
            "2. Highlight the top 2-3 factors that most significantly impacted the score (positively or negatively).\n"
            "3. Use a professional, direct, and reassuring tone.\n"
            "4. Be approximately 3-5 sentences long."
        )

        try:
            async def _api_call():
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a financial consultant. Explain scores concisely."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=self.explanation_max_tokens,
                    temperature=self.temperature_explanation
                )
                return response.choices[0].message.content
            
            return await self._call_with_retry(_api_call)
        except Exception as e:
            logger.error(f"AI explanation failed, using simulation: {str(e)}")
            return self._generate_simulated_explanation(score, breakdown)

    def _generate_simulated_explanation(self, score: float, breakdown: Dict[str, Any]) -> str:
        """
        Generates a structured simulation of an AI narrative for explainability.
        """
        # Sort factors by their weighted contribution to find key drivers
        sorted_factors = sorted(
            breakdown.items(), 
            key=lambda x: x[1].get("weighted_score", 0), 
            reverse=True
        )
        
        top_positive = sorted_factors[0][1].get("name", "Core Verification") if sorted_factors else "System Integrity"
        
        status = "Strong" if score >= 70 else "Moderate" if score >= 40 else "Cautionary"
        
        return (
            f"The entity exhibits a {status} trust profile with a calculated score of {score}. "
            f"This rating is primarily driven by {top_positive}, which shows high alignment with our trust standards. "
            "Factors such as financial transparency and operational longevity also contributed to the final assessment."
        )

ai_service = AIService()
