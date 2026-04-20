#!/usr/bin/env python3
import requests
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

API_NINJAS_KEY = os.getenv("API_NINJAS_KEY", "")

def get_current_date():
    """Get current date and time"""
    now = datetime.now()
    return {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "day": now.strftime("%A"),
        "formatted": now.strftime("%B %d, %Y")
    }

def get_holidays(country="US", year=None):
    """Get holidays for a country using API Ninjas"""
    if not API_NINJAS_KEY:
        print("Warning: API_NINJAS_KEY not set")
        return []
    
    # API Ninjas free tier only supports current year
    current_year = datetime.now().year
    if year and year != current_year:
        print(f"Note: API Ninjas free tier only supports current year ({current_year})")
        return []
    
    # API Ninjas Holidays endpoint
    url = "https://api.api-ninjas.com/v1/holidays"
    params = {
        "country": country
        # Note: year parameter requires premium subscription
    }
    headers = {
        "X-Api-Key": API_NINJAS_KEY
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        if response.status_code == 200:
            holidays_data = response.json()
            holidays = []
            for h in holidays_data:
                holidays.append({
                    "date": h["date"],
                    "name": h["name"],
                    "type": h.get("type", "Holiday"),
                    "country": h.get("country", country)
                })
            return holidays
        else:
            print(f"API Ninjas error: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        print(f"API Ninjas error: {e}")
        return []

def get_upcoming_holidays(country="US", days=30):
    """Get upcoming holidays in the next N days"""
    today = datetime.now().date()
    end_date = today + timedelta(days=days)
    
    holidays = get_holidays(country)
    upcoming = []
    
    for holiday in holidays:
        holiday_date = datetime.strptime(holiday["date"], "%Y-%m-%d").date()
        if today <= holiday_date <= end_date:
            days_until = (holiday_date - today).days
            holiday["days_until"] = days_until
            upcoming.append(holiday)
    
    return sorted(upcoming, key=lambda x: x["days_until"])

def check_date_info(date_str):
    """Check if a specific date is a holiday"""
    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d")
        
        # Check both US and Indian holidays
        for country in ["US", "IN"]:
            holidays = get_holidays(country, year=target_date.year)
            
            for holiday in holidays:
                if holiday["date"] == date_str:
                    return {
                        "is_holiday": True,
                        "name": holiday["name"],
                        "type": holiday["type"],
                        "date": date_str,
                        "country": country
                    }
        
        return {
            "is_holiday": False,
            "day": target_date.strftime("%A"),
            "formatted": target_date.strftime("%B %d, %Y"),
            "date": date_str
        }
    except Exception as e:
        return {"error": str(e)}

def get_week_dates(offset=0):
    """Get dates for current week or offset weeks"""
    today = datetime.now().date()
    start = today - timedelta(days=today.weekday()) + timedelta(weeks=offset)
    
    week = []
    for i in range(7):
        date = start + timedelta(days=i)
        week.append({
            "date": date.strftime("%Y-%m-%d"),
            "day": date.strftime("%A"),
            "formatted": date.strftime("%b %d")
        })
    
    return week

def search_holiday_by_name(name, country="IN"):
    """Search for a holiday by name in a specific country"""
    today = datetime.now().date()
    current_year = today.year
    
    # API Ninjas free tier only returns current year
    holidays = get_holidays(country)
    
    for holiday in holidays:
        # Fuzzy match: check if search term is in holiday name
        if name.lower() in holiday["name"].lower():
            holiday_date = datetime.strptime(holiday["date"], "%Y-%m-%d").date()
            if holiday_date >= today:
                days_until = (holiday_date - today).days
                return {
                    "found": True,
                    "date": holiday["date"],
                    "name": holiday["name"],
                    "type": holiday["type"],
                    "days_until": days_until,
                    "formatted": holiday_date.strftime("%B %d, %Y")
                }
    
    return {"found": False, "message": f"No upcoming holiday found matching '{name}' in {current_year}"}

def parse_natural_date(text):
    """Parse natural language date references and return actual date"""
    text_lower = text.lower().strip()
    today = datetime.now().date()
    
    # This week
    if "this week" in text_lower:
        end_of_week = today + timedelta(days=(6 - today.weekday()))
        return {
            "type": "range",
            "start": today.strftime("%Y-%m-%d"),
            "end": end_of_week.strftime("%Y-%m-%d"),
            "description": f"This week ({today.strftime('%b %d')} - {end_of_week.strftime('%b %d')})"
        }
    
    # Next week
    if "next week" in text_lower:
        next_monday = today + timedelta(days=(7 - today.weekday()))
        next_sunday = next_monday + timedelta(days=6)
        return {
            "type": "range",
            "start": next_monday.strftime("%Y-%m-%d"),
            "end": next_sunday.strftime("%Y-%m-%d"),
            "description": f"Next week ({next_monday.strftime('%b %d')} - {next_sunday.strftime('%b %d')})"
        }
    
    # Tomorrow
    if "tomorrow" in text_lower:
        tomorrow = today + timedelta(days=1)
        return {
            "type": "single",
            "date": tomorrow.strftime("%Y-%m-%d"),
            "description": f"Tomorrow ({tomorrow.strftime('%B %d, %Y')})"
        }
    
    # Today
    if "today" in text_lower:
        return {
            "type": "single",
            "date": today.strftime("%Y-%m-%d"),
            "description": f"Today ({today.strftime('%B %d, %Y')})"
        }
    
    # Search for holidays in both India and US
    for country in ["IN", "US"]:
        result = search_holiday_by_name(text_lower, country)
        if result.get("found"):
            return {
                "type": "single",
                "date": result["date"],
                "description": f"{result['name']} ({result['formatted']})",
                "is_holiday": True,
                "days_until": result["days_until"],
                "country": country
            }
    
    return {
        "type": "unknown",
        "description": f"Could not find date for: {text}"
    }




