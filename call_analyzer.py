"""
Call Transcript Analyzer - Backend Processing
Handles both Task 1 (Call Analysis) and Task 2 (Payment Validation)
Using Groq API with Llama models
"""

import json
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
import os

class CallTranscriptAnalyzer:
    """Main analyzer class for debt collection call transcripts"""
    
    def __init__(self, api_key: str):
        """
        Initialize analyzer with Groq API key
        
        Args:
            api_key: Groq API key for LLM access
        """
        self.api_key = api_key
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.model = "llama-3.3-70b-versatile"  # Best Groq model for structured tasks
        self.sap_id = "70122200018"
        self.validation_api_url = "https://se-payment-verification-api.service.external.usea2.aws.prodigaltech.com"
    
    def analyze_call_transcript(self, transcript: List[Dict], transcript_id: str) -> Dict:
        """
        Complete analysis pipeline for a call transcript
        
        Args:
            transcript: List of conversation turns with role, stime, utterance, etime
            transcript_id: Unique identifier for the transcript
            
        Returns:
            Dictionary containing both Task 1 and Task 2 results
        """
        # Task 1: Extract call analysis information
        task1_results = self._extract_call_analysis(transcript)
        
        # Task 2: Extract payment info and validate
        task2_results = self._extract_and_validate_payment(transcript, transcript_id)
        
        return {
            "transcript_id": transcript_id,
            "task1_analysis": task1_results,
            "task2_payment": task2_results,
            "timestamp": datetime.now().isoformat()
        }
    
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
   - False if providing fake details or no real intention
3. customer_sentiment: 
   - classification: ONE of: "Satisfied", "Neutral", "Frustrated", "Hostile"
   - description: 1-2 sentence explanation of the sentiment
4. agent_performance: 2-3 sentence assessment of how the agent handled the call
   - Consider: professionalism, patience, problem-solving, communication clarity
5. timestamped_events: Array of key events with:
   - timestamp: "MM:SS" format calculated from stime field
   - event_type: ONE of: "disclosure", "offer_negotiation", "payment_setup_attempt", "customer_frustration"
   - description: One-line description of what happened

CRITICAL: Return ONLY a valid JSON object, no other text or explanation."""

        user_prompt = f"""Analyze this call transcript and extract the required information:

{json.dumps(transcript, indent=2)}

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
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 2000
                },
                timeout=30
            )
            
            response.raise_for_status()
            data = response.json()
            
            # Extract content from response
            content_text = data['choices'][0]['message']['content']
            
            # Clean and parse JSON
            content_text = content_text.strip()
            # Remove markdown code blocks if present
            if content_text.startswith("```"):
                content_text = content_text.split("```")[1]
                if content_text.startswith("json"):
                    content_text = content_text[4:]
                content_text = content_text.rsplit("```", 1)[0]
            
            result = json.loads(content_text.strip())
            return result
            
        except Exception as e:
            print(f"Error in Task 1 analysis: {e}")
            return {
                "error": str(e),
                "payment_attempted": False,
                "customer_intent": False,
                "customer_sentiment": {
                    "classification": "Neutral",
                    "description": "Analysis failed"
                },
                "agent_performance": "Unable to analyze",
                "timestamped_events": []
            }
    
    def _extract_and_validate_payment(self, transcript: List[Dict], transcript_id: str) -> Dict:
        """
        Task 2: Extract payment information and validate via API
        
        Returns:
            Dictionary with extracted payment info and API validation result
        """
        system_prompt = """You are a payment information extraction expert. Extract payment details from call transcripts and determine their validity.

Extract from the transcript:
- card_number: The EXACT card number as spoken (preserve all digits)
- expiry_date: Expiry date if mentioned (format: MM/YY)
- cvv: CVV/security code if mentioned
- cardholder_name: Name on the card
- amount: Payment amount negotiated/agreed upon

Then determine if the payment is VALID or INVALID:

INVALID if:
- Card number length is NOT 12-16 digits
- Card number is clearly incomplete or wrong format
- Required information is missing
- Obvious signs of fake/test data

INVALID reasons:
- "invalid_card_number": Card number wrong length (<12 or >16 digits) or bad format
- "invalid_expiry": Expired date or unrealistic date
- "incomplete_information": Missing card number, name, or amount
- "suspected_fraud": Clear signs of fake data

VALID if:
- Card number is 12-16 digits
- Has cardholder name
- Has payment amount
- No obvious red flags

If multiple payment attempts exist, extract ALL attempts as an array.

Return ONLY valid JSON, no other text."""

        user_prompt = f"""Extract payment information from this transcript:

Transcript ID: {transcript_id}
SAP ID: {self.sap_id}

Transcript:
{json.dumps(transcript, indent=2)}

For EACH payment attempt in the transcript, return a JSON object:
{{
  "transcript_id": "{transcript_id}",
  "sap_id": "{self.sap_id}",
  "card_number": "extracted number as string",
  "expiry_date": "MM/YY or null",
  "cvv": "123 or null",
  "cardholder_name": "Name",
  "amount": 750.00,
  "is_valid": true/false,
  "failure_reason": "reason if invalid, otherwise null"
}}

If multiple attempts, return array of objects. If no payment attempt, return empty object."""

        try:
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 2000
                },
                timeout=30
            )
            
            response.raise_for_status()
            data = response.json()
            
            # Extract content from response
            content_text = data['choices'][0]['message']['content']
            
            # Clean and parse JSON
            content_text = content_text.strip()
            if content_text.startswith("```"):
                content_text = content_text.split("```")[1]
                if content_text.startswith("json"):
                    content_text = content_text[4:]
                content_text = content_text.rsplit("```", 1)[0]
            
            extraction_result = json.loads(content_text.strip())
            
            # Handle both single object and array
            if isinstance(extraction_result, list):
                payment_data = extraction_result[-1] if extraction_result else {}
            else:
                payment_data = extraction_result
            
            # If no payment data extracted, return empty result
            if not payment_data or not payment_data.get("card_number"):
                return {
                    "extraction": {},
                    "api_response": {
                        "success": False,
                        "message": "No payment information found in transcript"
                    }
                }
            
            # Call validation API
            api_response = self._call_validation_api(payment_data)
            
            return {
                "extraction": payment_data,
                "api_response": api_response
            }
            
        except Exception as e:
            print(f"Error in Task 2 payment extraction: {e}")
            return {
                "error": str(e),
                "extraction": {},
                "api_response": {"success": False, "error": str(e)}
            }
    
    def _call_validation_api(self, payment_data: Dict) -> Dict:
        """
        Call the payment validation API
        
        Args:
            payment_data: Dictionary with payment information
            
        Returns:
            API response dictionary
        """
        try:
            response = requests.post(
                self.validation_api_url,
                json=payment_data,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "success": False,
                    "error": f"API returned status code {response.status_code}",
                    "details": response.text
                }
                
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": f"API request failed: {str(e)}"
            }
    
    def batch_process_transcripts(self, transcript_files: List[str]) -> List[Dict]:
        """
        Process multiple transcript files
        
        Args:
            transcript_files: List of file paths to JSON transcripts
            
        Returns:
            List of analysis results
        """
        results = []
        
        for file_path in transcript_files:
            try:
                # Extract transcript ID from filename
                transcript_id = os.path.splitext(os.path.basename(file_path))[0]
                
                # Load transcript
                with open(file_path, 'r') as f:
                    transcript = json.load(f)
                
                # Analyze
                result = self.analyze_call_transcript(transcript, transcript_id)
                results.append(result)
                
                print(f"✓ Processed {transcript_id}")
                
            except Exception as e:
                print(f"✗ Error processing {file_path}: {e}")
                results.append({
                    "transcript_id": transcript_id,
                    "error": str(e)
                })
        
        return results


def main():
    """Example usage"""
    
    # Initialize analyzer
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Please set GROQ_API_KEY environment variable")
    
    analyzer = CallTranscriptAnalyzer(api_key)
    
    # Example transcript
    sample_transcript = [
        {
            "role": "Assistant",
            "stime": 0,
            "utterance": "Thank you for calling Recovery Services Inc. I'm Daniel, a virtual agent.",
            "etime": 8
        },
        {
            "role": "User",
            "stime": 8,
            "utterance": "I want to pay off my account.",
            "etime": 11
        }
    ]
    
    # Analyze single transcript
    result = analyzer.analyze_call_transcript(sample_transcript, "transcript_001")
    
    # Print results
    print(json.dumps(result, indent=2))
    
    # Batch process (if you have multiple files)
    # results = analyzer.batch_process_transcripts([
    #     "transcripts/transcript_001.json",
    #     "transcripts/transcript_002.json"
    # ])


if __name__ == "__main__":
    main()