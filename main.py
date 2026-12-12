"""
SurfaceCoat Pro: surface coating selection, analysis and optimization.

Run:  python main.py
"""

import ctypes
import sys

import customtkinter as ctk


def main():
    # Sharp text on high-DPI Windows screens.
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    ctk.set_appearance_mode("System")

    from gui.dashboard import App
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
