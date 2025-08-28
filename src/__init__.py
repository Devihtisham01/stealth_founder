# src/__init__.py
import sys
import os

# Auto-setup project path when src package is imported
def _setup_project_path():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

_setup_project_path()