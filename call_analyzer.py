"""
Call Transcript Analyzer - Backend Processing
Handles both Task 1 (Call Analysis) and Task 2 (Payment Validation)
Using Groq API with Llama models
"""

import json
import re
import requests
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import os


ALLOWED_FAILURE_REASONS = {
    "none",
    "invalid_card_length",
    "invalid_args",
    "expired_card",
    "special_characters",
    "invalid_cvv_length",
}


class CallTranscriptAnalyzer:
    """Main analyzer class for debt collection call transcripts"""

    def __init__(self, api_key: str):
        """
        Initialize analyzer with Groq API key

        Args:
            api_key: Groq API key for LLM access
        """
        self.api_key = api_key
        # Groq OpenAI-compatible chat completions endpoint
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.model = "llama-3.3-70b-versatile"  # Best Groq model for structured tasks

        # Student/SAP ID
        self.student_id = "70122200018"

        # Mock validation server (MUST include /api/validate-payment)
        self.validation_api_base = "https://se-payment-verification-api.service.external.usea2.aws.prodigaltech.com"
        self.validation_api_url = f"{self.validation_api_base}/api/validate-payment"

    # --------------------------- Public API --------------------------- #

    def analyze_call_transcript(self, transcript: List[Dict], transcript_id: str) -> Dict:
        """
        Complete analysis pipeline for a call transcript

        Args:
            transcript: List of conversation turns with role, stime, utterance, etime
            transcript_id: Unique identifier for the transcript (use the filename)

        Returns:
            Dictionary containing both Task 1 and Task 2 results
        """
        # Task 1: Extract call analysis information
        task1_results = self._extract_call_analysis(transcript)

        # Task 2: Extract ALL payment attempts and validate each
        task2_results = self._extract_and_validate_payment(transcript, transcript_id)

        return {
            "transcript_id": transcript_id,
            "task1_analysis": task1_results,
            "task2_payment": task2_results,
            "timestamp": datetime.now().isoformat(),
        }

    # --------------------------- Task 1 --------------------------- #

    def _extract_call_analysis(self, transcript: List[Dict]) -> Dict:
        """
        Task 1: Extract structured information from call transcript

        Returns:
            Dictionary with payment_attempted, customer_intent, sentiment,
            agent_performance, and timestamped_events
        """
        system_prompt = """You are an expert at analyzing debt collection call transcripts. Extract structured information accurately.

For each transcript, extract:
1. payment_attempted (boolean): Was a payment setup attempted during this call?
2. customer_intent (boolean): Did the customer have genuine intent to make a payment?
3. customer_sentiment:
   - classification: ONE of: "Satisfied", "Neutral", "Frustrated", "Hostile"
   - description: 1-2 sentence explanation of the sentiment
4. agent_performance: 2-3 sentence assessment of how the agent handled the call
   - Consider: professionalism, patience, problem-solving, communication clarity
5. timestamped_events: Array of key events with:
   - timestamp: "MM:SS" format calculated from stime field (use stime as seconds -> MM:SS)
   - event_type: ONE of: "disclosure", "offer_negotiation", "payment_setup_attempt", "customer_frustration"
   - description: One-line description of what happened

CRITICAL RULES:
- Return ONLY a valid JSON object, no other text or code fences.
- Use only information from the transcript.
"""

        user_prompt = f"""Analyze this call transcript and extract the required information:

{json.dumps(transcript, indent=2, ensure_ascii=False)}

Return the analysis as a JSON object with this exact structure:
{{
  "payment_attempted": true/false,
  "customer_intent": true/false,
  "customer_sentiment": {{
    "classification": "Satisfied/Neutral/Frustrated/Hostile",
    "description": "Brief explanation"
  }},
  "agent_performance": "Assessment of agent's handling",
  "timestamped_events": [
    {{
      "timestamp": "MM:SS",
      "event_type": "disclosure/offer_negotiation/payment_setup_attempt/customer_frustration",
      "description": "One-line description"
    }}
  ]
}}"""

        try:
            data = self._groq_chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                max_tokens=2000,
            )
            content_text = data["choices"][0]["message"]["content"].strip()
            content_text = self._strip_code_fences(content_text)
            result = json.loads(content_text)
            return result

        except Exception as e:
            # Safe fallback
            return {
                "error": f"Task 1 analysis failed: {e}",
                "payment_attempted": False,
                "customer_intent": False,
                "customer_sentiment": {
                    "classification": "Neutral",
                    "description": "Analysis failed",
                },
                "agent_performance": "Unable to analyze",
                "timestamped_events": [],
            }

    # --------------------------- Task 2 --------------------------- #

    def _extract_and_validate_payment(self, transcript: List[Dict], transcript_id: str) -> Dict:
        """
        Task 2: Extract ALL payment attempts and validate each via /api/validate-payment

        Returns:
            {
              "extraction": [attempt, ...],
              "api_results": [
                 {"attempt_index": i, "attempt": {...}, "request_payload": {...}, "api_response": {...}},
                 ...
              ]
            }
        """
        # Ask the LLM to produce an ARRAY of attempts with specific fields and allowed failure reasons
        system_prompt = """You are a payment information extraction expert.
Extract all payment attempts from the transcript and judge whether each attempt appears valid.

For each attempt, produce:
- card_number: EXACT digits as spoken/written (preserve spaces/dashes if present)
- expiry_date: string in MM/YY or MM/YYYY if present; else null
- cvv: string if present; else null
- cardholder_name: string if present, else null
- amount: number if present, else null
- is_valid: true if the info looks valid, else false
- failure_reason: choose exactly one from:
  ["none","invalid_card_length","invalid_args","expired_card","special_characters","invalid_cvv_length"]

IMPORTANT:
- If you mark is_valid=true, failure_reason must be "none".
- If fields are missing or obviously wrong, set is_valid=false and pick the right failure_reason.
- Return ONLY a JSON array (list) of attempts. No extra text or code fences.
"""

        user_prompt = f"""Transcript ID: {transcript_id}
Student ID: {self.student_id}

Transcript:
{json.dumps(transcript, indent=2, ensure_ascii=False)}

Return an ARRAY of attempts, e.g.:
[
  {{
    "card_number": "4927 6543 210",
    "expiry_date": null,
    "cvv": null,
    "cardholder_name": "James Anderson",
    "amount": 750.0,
    "is_valid": false,
    "failure_reason": "invalid_card_length"
  }}
]
"""

        try:
            data = self._groq_chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=2000,
            )
            content_text = data["choices"][0]["message"]["content"].strip()
            content_text = self._strip_code_fences(content_text)
            extraction_result = json.loads(content_text)

        except Exception as e:
            return {
                "extraction": [],
                "api_results": [],
                "error": f"Task 2 extraction failed: {e}",
            }

        # Normalize to list
        attempts: List[Dict[str, Any]] = (
            extraction_result if isinstance(extraction_result, list)
            else ([extraction_result] if extraction_result else [])
        )

        if not attempts:
            return {"extraction": [], "api_results": [], "message": "No payment attempts found"}

        # Validate each attempt: build correct payload & POST to /api/validate-payment
        results = []
        for idx, attempt in enumerate(attempts, start=1):
            payload = self._to_api_payload(attempt, transcript_id)
            api_resp = self._call_validation_api(payload)
            results.append(
                {
                    "attempt_index": idx,
                    "attempt": attempt,
                    "request_payload": payload,
                    "api_response": api_resp,
                }
            )

        return {"extraction": attempts, "api_results": results}

    # --------------------------- HTTP & Helpers --------------------------- #

    def _groq_chat(self, messages: List[Dict[str, str]], temperature: float, max_tokens: int) -> Dict:
        """Call Groq Chat Completions."""
        response = requests.post(
            self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=60,
        )
        response.raise_for_status()
        return response.json()

    def _call_validation_api(self, payload: Dict) -> Dict:
        """
        Call the mock payment validation API.

        Payload MUST match OpenAPI:
        {
          "id": string,
          "student_id": string,
          "payment_valid": boolean,
          "failure_reason": string in ALLOWED_FAILURE_REASONS,
          "credentials": {
             "cardholderName": string,
             "cardNumber": string,
             "cvv": string (3-4),
             "expiryMonth": int|string,
             "expiryYear": int|string
          },
          "amount": number|string
        }
        """
        try:
            r = requests.post(
                self.validation_api_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30,
            )
            # Server returns a JSON success/failure body
            if r.headers.get("content-type", "").startswith("application/json"):
                return r.json()
            return {
                "success": False,
                "message": f"Non-JSON response ({r.status_code})",
                "details": r.text,
            }
        except requests.RequestException as e:
            return {"success": False, "message": "Network error", "details": str(e)}

    # --------------------------- Mapping & Parsing --------------------------- #

    @staticmethod
    def _strip_code_fences(text: str) -> str:
        if text.startswith("```"):
            # remove the first fence
            body = text.split("```", 1)[1]
            # drop optional 'json'
            if body.lstrip().startswith("json"):
                body = body.lstrip()[4:]
            # remove trailing fence if present
            if "```" in body:
                body = body.rsplit("```", 1)[0]
            return body.strip()
        return text

    @staticmethod
    def _split_expiry(expiry: Optional[str]) -> Tuple[str, str]:
        """
        Parse "MM/YY" or "MM/YYYY" into ("M", "YYYY") as strings.
        Return ("0","0") if missing/invalid. Allows dash as separator too.
        """
        if not expiry or not isinstance(expiry, str):
            return "0", "0"
        m = re.match(r"^\s*(\d{1,2})\s*[/\-]\s*(\d{2,4})\s*$", expiry)
        if not m:
            return "0", "0"
        mm = str(int(m.group(1)))  # normalize 08 -> "8"
        yy = int(m.group(2))
        yyyy = yy + 2000 if yy < 100 else yy
        return mm, str(yyyy)

    @staticmethod
    def _has_special_chars(card_number: str) -> bool:
        """
        True if characters other than digits, spaces or dashes appear.
        """
        for ch in card_number:
            if not (ch.isdigit() or ch in (" ", "-")):
                return True
        return False

    def _map_failure_reason(
        self,
        card_number: Optional[str],
        cvv: Optional[str],
        exp_m: str,
        exp_y: str,
        is_valid_flag: Optional[bool],
        raw_reason: Optional[str],
    ) -> Tuple[bool, str]:
        """
        Map LLM's notion of validity + reason into the server's allowed reasons.
        Enforce consistency (valid -> reason 'none').
        """
        valid = bool(is_valid_flag)
        # Normalize incoming reason to allowed set
        r = (raw_reason or "").strip().lower().replace(" ", "_")
        if r not in ALLOWED_FAILURE_REASONS:
            r = "none" if valid else "invalid_args"

        # If invalid, sharpen mapping based on basic checks
        cn = card_number or ""
        digits = "".join(ch for ch in cn if ch.isdigit())
        if not valid:
            if cn and self._has_special_chars(cn):
                r = "special_characters"
            elif digits and (len(digits) < 12 or len(digits) > 16):
                r = "invalid_card_length"
            elif cvv and (len(str(cvv)) not in (3, 4)):
                r = "invalid_cvv_length"
            elif exp_m == "0" or exp_y == "0":
                r = "invalid_args"
            else:
                # If we can compute expiry in the past, mark expired
                try:
                    now = datetime.now()
                    em = int(exp_m)
                    ey = int(exp_y)
                    if ey < now.year or (ey == now.year and em < now.month):
                        r = "expired_card"
                except Exception:
                    pass

        # If valid, reason must be 'none'
        if valid:
            r = "none"
        return valid, r

    def _to_api_payload(self, attempt: Dict[str, Any], transcript_id: str) -> Dict[str, Any]:
        """
        Convert a single LLM attempt object into the exact payload schema the server expects.
        """
        card_number = attempt.get("card_number") or attempt.get("cardNumber") or ""
        name = attempt.get("cardholder_name") or attempt.get("cardholderName") or "Unknown"
        cvv = str(attempt.get("cvv")) if attempt.get("cvv") not in (None, "") else "000"
        amount = attempt.get("amount")
        # Allow number or string; default to "0" if missing
        if amount is None:
            amount = "0"

        exp_m, exp_y = self._split_expiry(attempt.get("expiry_date") or attempt.get("expiry"))

        # Decide validity + map reason to allowed set
        is_valid_flag = attempt.get("is_valid")
        raw_reason = attempt.get("failure_reason")
        payment_valid, failure_reason = self._map_failure_reason(
            card_number, cvv, exp_m, exp_y, is_valid_flag, raw_reason
        )

        payload = {
            "id": transcript_id,                # REQUIRED: use uploaded filename
            "student_id": self.student_id,      # REQUIRED: student_id key (SAP)
            "payment_valid": payment_valid,     # REQUIRED: boolean
            "failure_reason": failure_reason,   # REQUIRED: always present; "none" if valid
            "credentials": {                    # REQUIRED object with all fields
                "cardholderName": name,
                "cardNumber": card_number,
                "cvv": cvv,
                "expiryMonth": exp_m,          # int or numeric-string ok per spec
                "expiryYear": exp_y,           # int or numeric-string ok per spec
            },
            "amount": amount,                   # number or string
        }
        return payload


# --------------------------- CLI / Example --------------------------- #

def main():
    """Example usage"""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Please set GROQ_API_KEY environment variable")

    analyzer = CallTranscriptAnalyzer(api_key)

    # Example transcript (short)
    sample_transcript = [
        {
            "role": "Assistant",
            "stime": 0,
            "utterance": "Thank you for calling Recovery Services Inc. I'm Daniel, a virtual agent.",
            "etime": 8,
        },
        {
            "role": "User",
            "stime": 8,
            "utterance": "I want to pay off my account.",
            "etime": 11,
        },
        {
            "role": "Assistant",
            "stime": 57,
            "utterance": "Great. We accept Visa and Mastercard. What's your card number?",
            "etime": 63,
        },
        {
            "role": "User",
            "stime": 63,
            "utterance": "Four nine two seven six five four three two one zero.",
            "etime": 70,
        },
    ]

    # Use a realistic filename as transcript_id (this should be the uploaded filename in the app)
    transcript_id = "sample_transcript.json"

    result = analyzer.analyze_call_transcript(sample_transcript, transcript_id)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
