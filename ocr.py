import easyocr
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import re
from datetime import datetime
import os

# --- 1. Regex Definitions ---
DATE_REGEX = re.compile(r"(^|[^0-9\w])(([0-9]{1,2}\s*[/\-\.]\s*){1,2}([0-9]{4}|[0-9]{2}))\b")
MONTH_NAMES = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|January|February|March|April|May|June|July|August|September|October|November|December)"
MONTH_DATE_REGEX = re.compile(r"\b(" + MONTH_NAMES + r"[\s\-\.]*([0-9]{4}|[0-9]{2}))\b", re.IGNORECASE)


# --- 2. Date Parsing Function ---
def parse_date_string(s):
    """Parses a date string from common formats."""
    s = s.strip().replace('-', '/').replace('.', '/')
    
    for fmt in ("%m/%y", "%m/%Y", "%d/%m/%y", "%m/%d/%y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(s, fmt)
            if fmt == "%m/%Y" or fmt == "%m/%y":
                return dt.replace(day=1).date()
            return dt.date()
        except ValueError:
            pass
            
    s = s.replace('/', ' ')
    try:
        return datetime.strptime(s, "%b %y").replace(day=1).date()
    except ValueError: pass
    try:
        return datetime.strptime(s, "%B %y").replace(day=1).date()
    except ValueError: pass
    try:
        return datetime.strptime(s, "%b %Y").replace(day=1).date()
    except ValueError: pass
    try:
        return datetime.strptime(s, "%B %Y").replace(day=1).date()
    except ValueError: pass
        
    return None


# --- 3. Preprocessing Function  ---
def preprocess_image(image_path):
    """
    Preprocesses the image for better OCR accuracy.
    This is a GENTLER version: Upscale, grayscale, and simple contrast.
    """
    try:
        img = Image.open(image_path)
    except Exception as e:
        print(f"Error opening image {image_path}: {e}")
        return None

    w, h = img.size
    img = img.resize((w * 3, h * 3), Image.LANCZOS)
    img = img.convert("L")
    
    # --- REMOVED ImageOps.autocontrast(img) ---
    
    enhancer = ImageEnhance.Contrast(img)
    # --- REDUCED contrast enhancement to be gentler ---
    img = enhancer.enhance(1.3) 

    debug_image_path = "debug_processed.jpg"
    img.save(debug_image_path)
    print(f"Saved {debug_image_path} to show the gentler preprocessed image.")
    return debug_image_path


# --- 4. Main OCR and Expiry Logic ---
def find_best_expiry(image_path_to_read, reader):
    """
    Finds dates using easyocr on a *given* image path.
    """
    try:
        results = reader.readtext(image_path_to_read)
    except Exception as e:
        print(f"Error running easyocr: {e}")
        return None

    dates_found = []
    all_text = " ".join([text for (bbox, text, prob) in results])

    print(f"\n--- All Words Found (from {image_path_to_read}) ---")
    print(all_text)
    print("-------------------------------------------------------\n")

    # 2. Check for NUMERIC dates
    for date_match in DATE_REGEX.finditer(all_text):
        date_str_with_spaces = date_match.group(2)
        date_str = re.sub(r'\s+', '', date_str_with_spaces)
        parsed_dt = parse_date_string(date_str)
        if parsed_dt:
            dates_found.append({ 'text': date_str, 'date': parsed_dt })

    # 3. Check for TEXT dates
    for month_match in MONTH_DATE_REGEX.finditer(all_text):
        date_str = month_match.group(1)
        parsed_dt = parse_date_string(date_str)
        if parsed_dt:
            dates_found.append({ 'text': date_str, 'date': parsed_dt })

    print("--- Detected Dates (Combined Logic) ---")
    for d in dates_found:
         print(f"  > {d['text']} (parsed as: {d['date']})")
    print("---------------------------------------")

    # 4. Selection Logic: Find the latest date
    if not dates_found:
        print("\nStrategy: No dates found.")
        return None
    
    unique_dates = {d['date']: d for d in dates_found}.values()
    chosen = max(unique_dates, key=lambda x: x['date'])
    
    print(f"\nStrategy: Found {len(unique_dates)} unique date(s).")
    print(f"Choosing the latest (biggest) one: {chosen['text']}")
    return chosen


# --- 5. Main Execution Block ---
if __name__ == "__main__":
    
    print("Loading easyocr model... (This may take a moment)")
    try:
        reader = easyocr.Reader(['en']) 
        print("Model loaded.")
    except Exception as e:
        print(f"Error loading easyocr model: {e}")
        print("Please ensure you have an internet connection for the first run.")
        exit()
    
    target_image_path = "test_images/image10.jpg" 
    
    if not os.path.exists(target_image_path):
        print(f"Error: Image file not found at '{target_image_path}'")
    else:
        
        # --- ATTEMPT 1: Try the ORIGINAL image first ---
        print("\n--- Attempt 1: Running OCR on ORIGINAL image ---")
        chosen = find_best_expiry(target_image_path, reader)

        # --- ATTEMPT 2: If nothing found, try PREPROCESSING ---
        if not chosen:
            print("\n⚠️ No date found on original. \nAttempt 2: Running with PREPROCESSING ---")
            
            # 1. Preprocess the image (now using the GENTLER version)
            processed_path = preprocess_image(target_image_path)
            
            if processed_path:
                # 2. Pass the preprocessed image path to the function
                chosen = find_best_expiry(processed_path, reader)

        # --- FINAL RESULT ---
        if chosen:
            print(f"\n✅➡️ Chosen expiry candidate: {chosen['text']} (parsed as: {chosen['date']})")
        else:
            print("\n⚠️❌ No date candidate found on any attempt.")