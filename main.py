import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.app import LivePilotApp

if __name__ == "__main__":
    app = LivePilotApp()
    app.run()
