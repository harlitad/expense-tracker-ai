#!/usr/bin/env python3
"""
Script untuk test API secara manual.
Jalankan setelah server running: uvicorn main:app --reload
"""

import requests
import json

BASE_URL = "http://localhost:8000"


def test_chat():
    """Test chat endpoint"""
    print("\n🧪 Testing POST /chat")
    print("-" * 50)
    
    response = requests.post(
        f"{BASE_URL}/chat",
        json={"message": "tadi sore kopi sama roti 45 ribu"}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    if response.status_code == 201:
        return response.json()["id"]  # Return draft ID
    return None


def test_list_drafts():
    """Test list drafts"""
    print("\n🧪 Testing GET /drafts")
    print("-" * 50)
    
    response = requests.get(f"{BASE_URL}/drafts")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_confirm_draft(draft_id: int, confirmed: bool = True, corrections: str = None):
    """Test confirm draft"""
    print(f"\n🧪 Testing POST /drafts/{draft_id}/confirm")
    print("-" * 50)
    
    payload = {"confirmed": confirmed}
    if corrections:
        payload["corrections"] = corrections
    
    response = requests.post(
        f"{BASE_URL}/drafts/{draft_id}/confirm",
        json=payload
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_list_expenses():
    """Test list expenses"""
    print("\n🧪 Testing GET /expenses")
    print("-" * 50)
    
    response = requests.get(f"{BASE_URL}/expenses")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False, default=str)}")


def test_get_draft(draft_id: int):
    """Test get draft by ID"""
    print(f"\n🧪 Testing GET /drafts/{draft_id}")
    print("-" * 50)
    
    response = requests.get(f"{BASE_URL}/drafts/{draft_id}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


if __name__ == "__main__":
    print("=" * 50)
    print("🚀 Expense Tracker AI - API Testing")
    print("=" * 50)
    print("\n⚠️  Pastikan server sudah running: uvicorn main:app --reload")
    print()
    
    try:
        # Test 1: Chat expense
        draft_id = test_chat()
        
        if draft_id:
            # Test 2: Get draft detail
            test_get_draft(draft_id)
            
            # Test 3: List all drafts
            test_list_drafts()
            
            # Test 4: Confirm draft
            confirm = input("\n❓ Confirm draft? (y/n): ").lower().strip()
            if confirm == 'y':
                test_confirm_draft(draft_id, confirmed=True)
                
                # Test 5: List expenses (should show confirmed expense)
                test_list_expenses()
            else:
                print("Skipping confirmation...")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Tidak bisa connect ke server!")
        print("   Pastikan server sudah running di http://localhost:8000")
    except Exception as e:
        print(f"\n❌ Error: {e}")

