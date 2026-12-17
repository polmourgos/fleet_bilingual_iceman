"""
Configuration settings for Fleet Management System
"""
import os
from tkinter import font

# Database configuration
DB_PATH = "fleet.db"
IMAGES_DIR = "images"
TANK_MIN_LEVEL = 500
TANK_CAPACITY = 10000  # Συνολική χωρητικότητα δεξαμενής σε λίτρα
DEFAULT_PASSWORD = "1"
SETTINGS_FILE = "user_settings.json"  # Αρχείο για αποθήκευση ρυθμίσεων χρήστη

import json

def save_user_setting(key, value):
    """Save user setting to file"""
    try:
        # Load existing settings
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                settings = json.load(f)
        except FileNotFoundError:
            settings = {}
        
        # Update setting
        settings[key] = value
        
        # Save back to file
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
        
        return True
    except Exception as e:
        print(f"Error saving setting {key}: {e}")
        return False

def load_user_setting(key, default_value=None):
    """Load user setting from file"""
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            settings = json.load(f)
        return settings.get(key, default_value)
    except FileNotFoundError:
        return default_value
    except Exception as e:
        print(f"Error loading setting {key}: {e}")
        return default_value

# Font configuration - using system fonts for better compatibility
def get_system_fonts():
    """Get available system fonts"""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        available_fonts = list(font.families())
        root.destroy()
        
        # Preferred fonts in order
        preferred_fonts = ["Segoe UI", "Arial", "Helvetica", "DejaVu Sans"]
        
        for font_name in preferred_fonts:
            if font_name in available_fonts:
                return font_name
        
        return "TkDefaultFont"
    except:
        return "TkDefaultFont"

SYSTEM_FONT = get_system_fonts()

def get_adaptive_font_sizes(screen_width=None, screen_height=None):
    """Get font sizes adapted to screen size"""
    if screen_width is None or screen_height is None:
        # Default sizes for unknown screen
        return {
            'FONT_BIG': (SYSTEM_FONT, 18, "bold"),
            'FONT_NORMAL': (SYSTEM_FONT, 12),
            'FONT_SMALL': (SYSTEM_FONT, 10),
            'FONT_TITLE': (SYSTEM_FONT, 16, "bold"),
            'FONT_SUBTITLE': (SYSTEM_FONT, 14, "bold")
        }
    
    # Calculate font sizes based on screen resolution
    if screen_width < 1366:  # Small laptop screens
        return {
            'FONT_BIG': (SYSTEM_FONT, 14, "bold"),
            'FONT_NORMAL': (SYSTEM_FONT, 10),
            'FONT_SMALL': (SYSTEM_FONT, 8),
            'FONT_TITLE': (SYSTEM_FONT, 12, "bold"),
            'FONT_SUBTITLE': (SYSTEM_FONT, 11, "bold")
        }
    elif screen_width < 1920:  # Standard laptop/desktop screens
        return {
            'FONT_BIG': (SYSTEM_FONT, 16, "bold"),
            'FONT_NORMAL': (SYSTEM_FONT, 11),
            'FONT_SMALL': (SYSTEM_FONT, 9),
            'FONT_TITLE': (SYSTEM_FONT, 14, "bold"),
            'FONT_SUBTITLE': (SYSTEM_FONT, 12, "bold")
        }
    else:  # Large desktop monitors
        return {
            'FONT_BIG': (SYSTEM_FONT, 18, "bold"),
            'FONT_NORMAL': (SYSTEM_FONT, 12),
            'FONT_SMALL': (SYSTEM_FONT, 10),
            'FONT_TITLE': (SYSTEM_FONT, 16, "bold"),
            'FONT_SUBTITLE': (SYSTEM_FONT, 14, "bold")
        }

# Default font sizes (will be updated dynamically)
FONT_BIG = (SYSTEM_FONT, 18, "bold")
FONT_NORMAL = (SYSTEM_FONT, 12)
FONT_SMALL = (SYSTEM_FONT, 10)
FONT_TITLE = (SYSTEM_FONT, 16, "bold")
FONT_SUBTITLE = (SYSTEM_FONT, 14, "bold")

# Color themes
# Color themes
THEMES = {
    "light": {
        "bg": "#F5F7FA",
        "fg": "#1F2937",
        "select_bg": "#2563EB",
        "select_fg": "#FFFFFF",
        "button_bg": "#2563EB",
        "button_fg": "#FFFFFF",
        "button_hover": "#1D4ED8",
        "entry_bg": "#FFFFFF",
        "tree_bg": "#FFFFFF",
        "frame_bg": "#FFFFFF",
        "accent": "#2563EB",
        "warning": "#D97706",
        "danger": "#DC2626",
        "success": "#16A34A",
        "info": "#0284C7",
        "border": "#DCE3EA",
        "text_muted": "#6B7280",
        "surface_alt": "#EEF2F7",
        "row_alt": "#F8FAFC"
    },
    "dark": {
        "bg": "#0F172A",
        "fg": "#E5E7EB",
        "select_bg": "#3B82F6",
        "select_fg": "#FFFFFF",
        "button_bg": "#3B82F6",
        "button_fg": "#FFFFFF",
        "button_hover": "#2563EB",
        "entry_bg": "#111827",
        "tree_bg": "#111827",
        "frame_bg": "#162033",
        "accent": "#3B82F6",
        "warning": "#F59E0B",
        "danger": "#EF4444",
        "success": "#22C55E",
        "info": "#38BDF8",
        "border": "#2D3B52",
        "text_muted": "#9CA3AF",
        "surface_alt": "#1B263B",
        "row_alt": "#1A2438"
    },
    "blue": {
        "bg": "#F2F7FC",
        "fg": "#1E293B",
        "select_bg": "#2F6FED",
        "select_fg": "#FFFFFF",
        "button_bg": "#2F6FED",
        "button_fg": "#FFFFFF",
        "button_hover": "#1F5AD6",
        "entry_bg": "#FFFFFF",
        "tree_bg": "#FFFFFF",
        "frame_bg": "#FFFFFF",
        "accent": "#2F6FED",
        "warning": "#D97706",
        "danger": "#DC2626",
        "success": "#16A34A",
        "info": "#0284C7",
        "border": "#D7E3F2",
        "text_muted": "#64748B",
        "surface_alt": "#EAF2FB",
        "row_alt": "#F7FAFE"
    },
    "green": {
        "bg": "#F3F8F5",
        "fg": "#1F2937",
        "select_bg": "#2F855A",
        "select_fg": "#FFFFFF",
        "button_bg": "#2F855A",
        "button_fg": "#FFFFFF",
        "button_hover": "#276749",
        "entry_bg": "#FFFFFF",
        "tree_bg": "#FFFFFF",
        "frame_bg": "#FFFFFF",
        "accent": "#2F855A",
        "warning": "#D97706",
        "danger": "#DC2626",
        "success": "#2F855A",
        "info": "#0284C7",
        "border": "#D7E6DC",
        "text_muted": "#6B7280",
        "surface_alt": "#EDF5F0",
        "row_alt": "#F7FBF8"
    },
    "purple": {
        "bg": "#F7F5FA",
        "fg": "#1F2937",
        "select_bg": "#7C5CBE",
        "select_fg": "#FFFFFF",
        "button_bg": "#7C5CBE",
        "button_fg": "#FFFFFF",
        "button_hover": "#6A4CA8",
        "entry_bg": "#FFFFFF",
        "tree_bg": "#FFFFFF",
        "frame_bg": "#FFFFFF",
        "accent": "#7C5CBE",
        "warning": "#D97706",
        "danger": "#DC2626",
        "success": "#16A34A",
        "info": "#0284C7",
        "border": "#E2DCEF",
        "text_muted": "#6B7280",
        "surface_alt": "#F1ECF8",
        "row_alt": "#FAF8FC"
    }
}
# Button styles
BUTTON_STYLES = {
    "primary": {
        "bg": "#2563EB",
        "fg": "#FFFFFF",
        "activebackground": "#1D4ED8",
        "activeforeground": "#FFFFFF",
        "relief": "flat",
        "borderwidth": 0,
        "padx": 18,
        "pady": 9,
        "font": FONT_NORMAL,
        "cursor": "hand2"
    },
    "success": {
        "bg": "#16A34A",
        "fg": "#FFFFFF",
        "activebackground": "#15803D",
        "activeforeground": "#FFFFFF",
        "relief": "flat",
        "borderwidth": 0,
        "padx": 18,
        "pady": 9,
        "font": FONT_NORMAL,
        "cursor": "hand2"
    },
    "warning": {
        "bg": "#D97706",
        "fg": "#FFFFFF",
        "activebackground": "#B45309",
        "activeforeground": "#FFFFFF",
        "relief": "flat",
        "borderwidth": 0,
        "padx": 18,
        "pady": 9,
        "font": FONT_NORMAL,
        "cursor": "hand2"
    },
    "danger": {
        "bg": "#DC2626",
        "fg": "#FFFFFF",
        "activebackground": "#B91C1C",
        "activeforeground": "#FFFFFF",
        "relief": "flat",
        "borderwidth": 0,
        "padx": 18,
        "pady": 9,
        "font": FONT_NORMAL,
        "cursor": "hand2"
    },
    "secondary": {
        "bg": "#EEF2F7",
        "fg": "#1F2937",
        "activebackground": "#E2E8F0",
        "activeforeground": "#1F2937",
        "relief": "flat",
        "borderwidth": 0,
        "padx": 18,
        "pady": 9,
        "font": FONT_NORMAL,
        "cursor": "hand2"
    }
}

# Logging configuration
LOGGING_CONFIG = {
    'filename': "fleet_manager.log",
    'level': "INFO",
    'format': "%(asctime)s %(levelname)s: %(message)s"
}