
from app.config import Settings
import os

def test_config():
    # Simulate environment variable with newline
    os.environ["GITHUB_TOKEN"] = "ghp_test_token\n"
    settings = Settings()
    print(f"Token: '{settings.GITHUB_TOKEN}'")
    print(f"Length: {len(settings.GITHUB_TOKEN)}")
    
    if "\n" in settings.GITHUB_TOKEN:
        print("FAILED: Newline still present")
    else:
        print("SUCCESS: Newline stripped")

if __name__ == "__main__":
    test_config()
