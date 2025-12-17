import json
import os
import requests
import time
from typing import Optional
from datetime import datetime
from dotenv import load_dotenv
from schemas import ParsedExpense

# Load environment variables from .env file
load_dotenv()


class AIParser:
    """
    Service to parse natural language into structured expense data.
    
    Uses external AI API (OpenAI, Anthropic, or custom LLM).
    For MVP, we can use OpenAI API or mock for testing.
    """
    
    def __init__(self):
        # Get API key from environment variable (from .env or system env)
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.api_base = os.getenv("AI_API_BASE", "https://api.openai.com/v1")
        self.model = os.getenv("AI_MODEL", "gpt-4o-mini")
        
        # Force mock parser for development (set USE_MOCK_PARSER=true in .env)
        self.force_mock = os.getenv("USE_MOCK_PARSER", "false").lower() == "true"
        
        # Log status (for debugging)
        if self.force_mock:
            print("🔧 AI Parser: Force using mock parser (USE_MOCK_PARSER=true)")
        elif self.api_key:
            print("✅ AI Parser: Using OpenAI API")
        else:
            print("⚠️  AI Parser: No API key found, using mock parser")
        
    def parse_expense(self, user_message: str) -> ParsedExpense:
        """
        Parse natural language message into structured expense data.
        
        Args:
            user_message: Natural language message from user
            
        Returns:
            ParsedExpense: Structured expense data
        """
        
        # System prompt for AI (in Indonesian for Indonesian product)
        system_prompt = """Kamu adalah AI assistant yang membantu parse pengeluaran dari chat natural language.

Tugas kamu:
1. Extract informasi: title, amount, category, waktu, currency
2. Return JSON dengan format:
{
    "title": "deskripsi singkat",
    "amount": 45000.0,
    "category": "Food",
    "occurred_at": "2024-01-15T17:00:00",
    "currency": "IDR"
}

Rules:
- Jika waktu tidak disebutkan, gunakan waktu sekarang
- Amount harus dalam bentuk angka (float)
- Category bisa null jika tidak jelas
- Currency default "IDR" untuk Indonesia
- Waktu format ISO 8601 dengan timezone
- Title harus singkat dan jelas

Contoh input: "tadi sore kopi sama roti 45 ribu"
Output: {
    "title": "Kopi & roti",
    "amount": 45000.0,
    "category": "Food",
    "occurred_at": "2024-01-15T17:00:00+07:00",
    "currency": "IDR"
}"""

        # If force mock or no API key, use mock for testing
        if self.force_mock or not self.api_key:
            return self._mock_parse(user_message)
        
        # Call OpenAI API with retry logic for rate limit
        # Reduce retries for free tier (more conservative)
        max_retries = 2  # Reduced from 3 to 2 for free tier
        retry_delay = 5  # Increased delay for free tier (5 seconds)
        
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    f"{self.api_base}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_message}
                        ],
                        "temperature": 0.3,
                        "response_format": {"type": "json_object"}
                    },
                    timeout=30
                )
                
                # Handle rate limit (429) with retry
                if response.status_code == 429:
                    if attempt < max_retries - 1:
                        retry_after = int(response.headers.get("Retry-After", retry_delay))
                        print(f"⚠️  Rate limit hit. Retrying after {retry_after} seconds... (attempt {attempt + 1}/{max_retries})")
                        time.sleep(retry_after)
                        continue
                    else:
                        print("❌ Rate limit exceeded. Using mock parser as fallback.")
                        return self._mock_parse(user_message)
                
                # Handle other errors
                response.raise_for_status()
                
                # Extract JSON from response
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                parsed_data = json.loads(content)
                
                # Convert to ParsedExpense
                return ParsedExpense(**parsed_data)
                
            except requests.exceptions.HTTPError as e:
                if response.status_code == 401:
                    print("❌ Invalid API key. Check your OPENAI_API_KEY in .env file")
                    return self._mock_parse(user_message)
                elif response.status_code == 429:
                    # Already handled above, but just in case
                    if attempt < max_retries - 1:
                        continue
                    print("❌ Rate limit exceeded. Using mock parser as fallback.")
                    return self._mock_parse(user_message)
                else:
                    print(f"⚠️  API error ({response.status_code}): {e}. Using mock parser.")
                    return self._mock_parse(user_message)
                    
            except Exception as e:
                # Fallback to mock if other API errors
                if attempt < max_retries - 1:
                    print(f"⚠️  Error: {e}. Retrying... (attempt {attempt + 1}/{max_retries})")
                    time.sleep(retry_delay)
                    continue
                print(f"❌ AI API error: {e}. Using mock parser as fallback.")
                return self._mock_parse(user_message)
        
        # Should not reach here, but just in case
        return self._mock_parse(user_message)
    
    def _mock_parse(self, user_message: str) -> ParsedExpense:
        """
        Mock parser for testing without API key.
        Simple keyword-based parsing (supports Indonesian).
        """
        message_lower = user_message.lower()
        
        # Extract amount (find numbers with Indonesian format)
        import re
        amount_match = re.search(r'(\d+)\s*(?:ribu|rb|k|ratus|juta|jt)', message_lower)
        if amount_match:
            amount = float(amount_match.group(1))
            if 'ribu' in message_lower or 'rb' in message_lower or 'k' in message_lower:
                amount *= 1000
            elif 'juta' in message_lower or 'jt' in message_lower:
                amount *= 1000000
        else:
            # Find regular numbers
            amount_match = re.search(r'(\d+)', user_message)
            amount = float(amount_match.group(1)) if amount_match else 0.0
        
        # Extract category (simple keyword matching - Indonesian support)
        category = None
        if any(word in message_lower for word in ['kopi', 'makan', 'food', 'restoran', 'warung']):
            category = "Food"
        elif any(word in message_lower for word in ['bensin', 'fuel', 'transport', 'grab', 'gojek']):
            category = "Transport"
        elif any(word in message_lower for word in ['belanja', 'shopping', 'supermarket']):
            category = "Shopping"
        
        # Extract title (get important words, skip numbers)
        words = re.findall(r'\b[a-zA-Z]+\b', user_message)
        title = " ".join(words[:5]) if words else "Expense"
        
        # Default time is now
        occurred_at = datetime.now()
        
        return ParsedExpense(
            title=title,
            amount=amount,
            category=category,
            occurred_at=occurred_at,
            currency="IDR"
        )

