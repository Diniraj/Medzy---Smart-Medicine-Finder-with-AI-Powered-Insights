"""
Utility functions for pharmacy operating hours.
"""
from datetime import datetime
from typing import Optional


def is_pharmacy_open(open_time: str, close_time: str, current_time: Optional[datetime] = None) -> bool:
    """
    Check if a pharmacy is currently open based on its operating hours.
    
    Args:
        open_time: Opening time in HH:MM format (e.g., '09:00')
        close_time: Closing time in HH:MM format (e.g., '21:00')
        current_time: Optional datetime to check (defaults to now)
    
    Returns:
        True if pharmacy is currently open, False otherwise
    """
    if current_time is None:
        current_time = datetime.now()
    
    try:
        # Clean and parse open and close times
        open_time = str(open_time).strip()
        close_time = str(close_time).strip()
        
        # Parse open and close times
        open_parts = open_time.split(':')
        close_parts = close_time.split(':')
        
        if len(open_parts) != 2 or len(close_parts) != 2:
            raise ValueError(f"Invalid time format: open_time={open_time}, close_time={close_time}")
        
        open_hour, open_minute = int(open_parts[0]), int(open_parts[1])
        close_hour, close_minute = int(close_parts[0]), int(close_parts[1])
        
        # Validate hour ranges
        if not (0 <= open_hour <= 23 and 0 <= close_hour <= 23):
            raise ValueError(f"Invalid hour range: open_hour={open_hour}, close_hour={close_hour}")
        if not (0 <= open_minute <= 59 and 0 <= close_minute <= 59):
            raise ValueError(f"Invalid minute range: open_minute={open_minute}, close_minute={close_minute}")
        
        # Get current time
        current_hour = current_time.hour
        current_minute = current_time.minute
        
        # Convert to minutes from midnight for easier comparison
        open_minutes = open_hour * 60 + open_minute
        close_minutes = close_hour * 60 + close_minute
        current_minutes = current_hour * 60 + current_minute
        
        # Check if current time is between open and close time
        # Handle case where close time is after midnight (e.g., closes at 1 AM next day)
        if close_minutes < open_minutes:
            # Pharmacy is open overnight (closes next day, e.g., 9 AM - 2 AM)
            # Open if current time is after open time OR before close time (next day)
            is_open = current_minutes >= open_minutes or current_minutes < close_minutes
        else:
            # Normal operating hours (same day, e.g., 9 AM - 9 PM)
            # Open if current time is >= open time AND < close time
            # Note: At exactly close time (e.g., 9:00 PM), pharmacy is closed
            is_open = current_minutes >= open_minutes and current_minutes < close_minutes
        
        return is_open
            
    except (ValueError, AttributeError, IndexError) as e:
        # If parsing fails, log error and assume pharmacy is open (safe default)
        import logging
        logging.warning(f"Error parsing pharmacy hours: open_time={open_time}, close_time={close_time}, error={e}")
        # Return True as safe default to avoid blocking users
        return True


def format_operating_hours(open_time: str, close_time: str) -> str:
    """
    Format operating hours for display with proper AM/PM.
    
    Args:
        open_time: Opening time in HH:MM format (24-hour, e.g., '09:00', '21:00')
        close_time: Closing time in HH:MM format (24-hour, e.g., '09:00', '21:00')
    
    Returns:
        Formatted string like "9:00 AM - 9:00 PM" or "8:00 AM - 10:00 PM"
    """
    try:
        open_hour, open_minute = map(int, open_time.split(':'))
        close_hour, close_minute = map(int, close_time.split(':'))
        
        # Convert to 12-hour format with AM/PM
        # Opening time (should be AM - morning)
        if open_hour == 0:
            open_hour_12 = 12
            open_am_pm = "AM"
        elif open_hour < 12:
            open_hour_12 = open_hour
            open_am_pm = "AM"
        elif open_hour == 12:
            open_hour_12 = 12
            open_am_pm = "PM"
        else:
            open_hour_12 = open_hour - 12
            open_am_pm = "PM"
        
        # Closing time (should be PM - evening)
        if close_hour == 0:
            close_hour_12 = 12
            close_am_pm = "AM"
        elif close_hour < 12:
            close_hour_12 = close_hour
            close_am_pm = "AM"
        elif close_hour == 12:
            close_hour_12 = 12
            close_am_pm = "PM"
        else:
            close_hour_12 = close_hour - 12
            close_am_pm = "PM"
        
        return f"{open_hour_12}:{open_minute:02d} {open_am_pm} - {close_hour_12}:{close_minute:02d} {close_am_pm}"
    except (ValueError, AttributeError) as e:
        # Fallback: return raw times if parsing fails
        return f"{open_time} - {close_time}"

