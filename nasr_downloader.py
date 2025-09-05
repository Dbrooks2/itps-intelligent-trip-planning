"""
FAA NASR Database Downloader
Downloads the latest FAA National Airspace System Resources data
"""
import requests
import zipfile
import os
from pathlib import Path
from datetime import datetime

def download_nasr_data():
    """Download latest FAA NASR 28-day subscription data"""
    
    # Note: The URL changes every 28 days. This is a recent one.
    # For production, you'd want to scrape the current URL from:
    # https://nfdc.faa.gov/webContent/28DaySub/
    
    base_url = "https://nfdc.faa.gov/webContent/28DaySub/"
    
    # Try to get the current effective date
    # For now, we'll use a known working URL pattern
    nasr_url = f"{base_url}extra/28DaySubscription_Effective_2024-12-05.zip"
    
    print("Downloading FAA NASR database...")
    print(f"URL: {nasr_url}")
    
    # Create data directory
    Path("data/nasr").mkdir(parents=True, exist_ok=True)
    
    try:
        # Download with progress
        response = requests.get(nasr_url, stream=True, timeout=300)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open("data/nasr/nasr_data.zip", "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        print(f"\rDownloading: {percent:.1f}%", end="", flush=True)
        
        print("\nDownload complete. Extracting...")
        
        # Extract the zip file
        with zipfile.ZipFile("data/nasr/nasr_data.zip", 'r') as zip_ref:
            zip_ref.extractall("data/nasr/")
        
        print("NASR data extracted successfully")
        
        # List available files
        nasr_files = list(Path("data/nasr").glob("*.txt"))
        print(f"\nAvailable NASR files ({len(nasr_files)}):")
        for f in sorted(nasr_files):
            size_mb = f.stat().st_size / (1024 * 1024)
            print(f"  {f.name} ({size_mb:.1f} MB)")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"Download failed: {e}")
        print("Trying alternative download method...")
        
        # Fallback: Try to find current URL by scraping
        try:
            import re
            main_page = requests.get("https://nfdc.faa.gov/webContent/28DaySub/", timeout=30)
            zip_links = re.findall(r'href="([^"]*28DaySubscription_Effective_[^"]*\.zip)"', main_page.text)
            
            if zip_links:
                current_url = f"https://nfdc.faa.gov/webContent/28DaySub/{zip_links[0]}"
                print(f"Found current URL: {current_url}")
                
                response = requests.get(current_url, stream=True, timeout=300)
                response.raise_for_status()
                
                with open("data/nasr/nasr_data.zip", "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                with zipfile.ZipFile("data/nasr/nasr_data.zip", 'r') as zip_ref:
                    zip_ref.extractall("data/nasr/")
                
                print("NASR data downloaded and extracted via fallback method")
                return True
            
        except Exception as fallback_error:
            print(f"Fallback download also failed: {fallback_error}")
            return False
    
    except Exception as e:
        print(f"Extraction failed: {e}")
        return False

if __name__ == "__main__":
    print("=== FAA NASR Database Downloader ===")
    print(f"Started at: {datetime.now()}")
    
    success = download_nasr_data()
    
    if success:
        print("\n✅ NASR download completed successfully!")
        print("Next step: Run 'python nasr_parser.py' to parse the data")
    else:
        print("\n❌ NASR download failed")
        print("You can manually download from: https://nfdc.faa.gov/webContent/28DaySub/")
        print("Extract the zip file to data/nasr/ directory")
