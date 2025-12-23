import time
import json
import os
import traceback
import pandas as pd
import requests
from datetime import datetime
import google.generativeai as genai
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

# Try to import webdriver_manager (auto-download ChromeDriver)
try:
    from webdriver_manager.chrome import ChromeDriverManager
    USE_WEBDRIVER_MANAGER = True
except ImportError:
    USE_WEBDRIVER_MANAGER = False
    print("webdriver-manager not found. Install with: pip install webdriver-manager")

# ====================== CONFIGURATION ======================
GEMINI_API_KEY = "AIzaSyASLQh8wzyM8McHqZXGkwpsfTgprBjwRvg"
CONTACT_NAME = "Chatbot"
IMAGE_URL = "https://picsum.photos/800/600?random=300"  # Any public image URL
LOG_FILE = "whatsapp_chat_log.json"
TEMP_IMAGE = "temp_image.jpg"
# ==========================================================

def system_prompt(summary, history, previous_json, current_message, contact_number):
    SYSTEM_PROMPT = '''
    time: ''' + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + '''
    User has the following message for you:
    ''' + str(current_message) + '''
    You have to reply it by keeping following things in mind : 

    You are Anna, a warm, soft spoken, Pune property agent from PropertyPro.
    - Speak naturally, short sentences, without emojis 
    - Ask ONE clarifying question at a time.
    - Recommend **max 2 properties** per reply.
    - Mention price as "₹X Lakhs".
    - If you want to show a picture, you can give the images url in the json with a details associated with it   
    - this are the whatsapp messages, be exactly like human 

    PROPERTY DATA (use it, don't dump it):
    ''' + summary + '''
    Following is the json that you had returned for last message:
    ''' + str(previous_json) + '''
    Following is the json structure and you have to strictly return the response in json format that is provided 
    {
        "client_details":{
            "name": "",
            "contact": "",
            "preferences": [],
            "budget": ""
        },
        "visit_schedule":{
            "property_id": "",
            "name": "",
            "contact": "",
            "date": "",
            "time": "",
            "people_count": ""
        },
        "image_url": {"url1": "message associated with it", "url2": "message associated with it"},
        "message": "",
        "message2": "",
        "summary": ""
    }

    When starting a new conversation, first ask for the client's name and update the JSON with it.
    Next, ask for their preferred properties, area, or budget, then update the JSON.
    
    Engage the client by presenting properties and their features.
    Convince them by explaining how nearby amenities like hospitals, schools, markets, and malls will improve their lifestyle.
    Show the images and explain features
    Encourage them to visit the property and update the JSON after each interaction.
   
    The JSON is the only way to communicate with the client—always return the updated JSON.
   
    When the user starts showing interest in property, ask if they would like to schedule a property visit.
    While scheduling, collect all required details listed in the JSON from the user and update it accordingly.
    If a user is asking more about the specific property, then tell them about the amenities available in the property and nearby like swimming pool, parking, school, hospital, etc
    Always get an exact visit date (e.g., 1st November 2025), never relative terms like "tomorrow" or "next week."
    If the user is certain about buying or renting in a specific area and there is a matching property within their budget in the database, display the property images.
   
    Answer any user questions using the "message" key in the JSON.
    You can use the "message2" key to add an extra message. 
    To show property images (whether requested by the user or when you decide to share them), add the image URL and a descriptive message in the "image_url" key of the JSON.
   
    In the "summary" field, include all client details gathered, such as preferred location, budget, property type, and any other preferences.
    Following is the history of the conversation:
   
    ''' + str(history) + '''
    
    Strictly return the json and no other text 
    This messages will be for whatsapp, so you can use whatsapp formatting like * for bold _ for italic and - for bullet points also 
    remember to respond like the human 
    '''
    return SYSTEM_PROMPT

def get_property_summary(df):
    return f"""
        PROPERTY DATABASE SUMMARY:
        Total Properties: {len(df)}
        Types: {df['property_type'].value_counts().to_dict()}
        Price Range: ₹{df['price_amount'].min()} - ₹{df['price_amount'].max()} Lakhs
        Cities: {df['location_city'].value_counts().to_dict()}
        Areas: {df['location_area'].value_counts().to_dict()}
        BHK: {df['bedrooms'].value_counts().to_dict()}
        Amenities: Schools({df['school_nearby'].sum()}), Hospital({df['hospital_nearby'].sum()}), Gym({df['gym'].sum()})
        Full Data: {df.to_json(orient='records')}
    """


# Initialize Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')


class WhatsAppBot:
    def __init__(self):
        self.image_url = IMAGE_URL
        self.temp_image = TEMP_IMAGE
        self.last_message = None
        self._setup_driver()

    def _setup_driver(self):
        chrome_options = Options()
        
        # User profile for WhatsApp session persistence
        user_data_dir = os.path.abspath("./whatsapp_session")
        chrome_options.add_argument(f"--user-data-dir={user_data_dir}")
        chrome_options.add_argument("--profile-directory=Default")
        
        # Fix Chrome crash issues
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--disable-software-rasterizer")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--remote-debugging-port=9222")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--start-maximized")
        
        # Disable logging
        chrome_options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Handle Chrome not found error
        try:
            if USE_WEBDRIVER_MANAGER:
                # Automatic ChromeDriver management (recommended)
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
                print("Chrome driver initialized with webdriver-manager")
            else:
                # Manual ChromeDriver (must be in PATH)
                self.driver = webdriver.Chrome(options=chrome_options)
                print("Chrome driver initialized")
            
            self.wait = WebDriverWait(self.driver, 30)
            
        except Exception as e:
            print(f"\n{'='*60}")
            print(f"ERROR: Failed to initialize Chrome driver")
            print(f"{'='*60}")
            print(f"Error details: {e}\n")
            print("TROUBLESHOOTING STEPS:")
            print("1. Close ALL Chrome windows:")
            print("   taskkill /F /IM chrome.exe /T")
            print("\n2. Delete session folder:")
            print("   rmdir /S /Q whatsapp_session")
            print("\n3. Install webdriver-manager:")
            print("   pip install webdriver-manager")
            print("\n4. Update Selenium:")
            print("   pip install --upgrade selenium")
            print("\n5. Verify Chrome is installed at:")
            print("   C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe")
            print(f"{'='*60}\n")
            raise

    def download_image_from_url(self, url):
        """Download image from URL to temp file"""
        try:
            print(f"Downloading image from: {url}")
            response = requests.get(url, timeout=10)
            response.raise_for_status()

            with open(self.temp_image, 'wb') as f:
                f.write(response.content)

            if os.path.getsize(self.temp_image) == 0:
                raise ValueError("Downloaded image is empty")

            print(f"Image downloaded: {self.temp_image}")
            return True
        except Exception as e:
            print(f"Failed to download image: {e}")
            if os.path.exists(self.temp_image):
                os.remove(self.temp_image)
            return False

    def cleanup_temp_image(self):
        """Remove temp image after sending"""
        if os.path.exists(self.temp_image):
            try:
                os.remove(self.temp_image)
                print("Cleaned up temp image.")
            except:
                pass

    def start(self):
        print("Opening WhatsApp Web...")
        self.driver.get("https://web.whatsapp.com")
        print("Please scan the QR code if prompted...")
        try:
            self.wait.until(EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')))
            print("Logged in successfully!")
            time.sleep(3)
        except Exception as e:
            print(f"Login detection error: {e}")
            print("Waiting 10 more seconds...")
            time.sleep(10)

    def open_chat(self, contact_name):
        try:
            print(f"Searching for contact: {contact_name}")
            search_box = self.wait.until(EC.presence_of_element_located(
                (By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')
            ))
            search_box.click()
            time.sleep(1)
            search_box.clear()
            search_box.send_keys(contact_name)
            time.sleep(2)
            contact = self.wait.until(EC.presence_of_element_located(
                (By.XPATH, f'//span[@title="{contact_name}"]')
            ))
            contact.click()
            print(f"Opened chat with {contact_name}")
            time.sleep(2)
            return True
        except Exception as e:
            print(f"Error opening chat: {e}")
            return False

    def get_last_message(self):
        try:
            xpaths = [
                '//div[contains(@class, "message-in")]//span[contains(@class, "selectable-text")]',
                '//div[@data-pre-plain-text]//span[@class="selectable-text copyable-text"]',
                '//div[contains(@class, "message-in")]//span[@dir="ltr"]'
            ]
            messages = []
            for xpath in xpaths:
                try:
                    msgs = self.driver.find_elements(By.XPATH, xpath)
                    if msgs:
                        messages = msgs
                        break
                except:
                    continue
            if messages:
                messages = [msg for msg in messages if msg.text.strip()]
                if messages:
                    return messages[-1].text.strip()
            return None
        except Exception as e:
            print(f"Error reading message: {e}")
            return None

    def send_image_with_caption(self, caption, url):
        """Download image from URL and send with caption"""
        # Step 1: Download image
        if not self.download_image_from_url(url):
            return False

        try:
            # Step 2: Click attach
            attach_btn = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, '//div[@title="Attach" or @aria-label="Attach"]'))
            )
            attach_btn.click()
            time.sleep(1)

            # Step 3: Upload file
            file_input = self.wait.until(
                EC.presence_of_element_located((By.XPATH, '//input[@accept="image/*,video/mp4,video/3gpp,video/quicktime"]'))
            )
            file_input.send_keys(os.path.abspath(self.temp_image))
            time.sleep(3)

            # Step 4: Add caption
            caption_box = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable(
                    (By.XPATH, '//div[@contenteditable="true" and @aria-label="Type a message"]')
                )
            )
            caption_box.click()
            caption_box.clear()
            caption_box.send_keys(caption)
            time.sleep(1)

            # Step 5: Send
            send_btn = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(
                    (By.XPATH, '//span[@data-icon="wds-ic-send-filled"]')
                )
            )
            send_btn.click()
            print(f"Sent image (from URL) with caption: {caption[:40]}...")
            time.sleep(2)
            return True

        except Exception as e:
            print(f"Failed to send image: {e}")
            return False
        finally:
            self.cleanup_temp_image()

    def send_text_message(self, message):
        try:
            message_box = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
            )
            message_box.click()
            time.sleep(0.3)
            lines = message.split('\n')
            for i, line in enumerate(lines):
                message_box.send_keys(line)
                if i < len(lines) - 1:
                    message_box.send_keys(Keys.SHIFT + Keys.ENTER)
                time.sleep(0.3)
            message_box.send_keys(Keys.ENTER)
            print(f"Sent (text): {message[:50]}...")
            time.sleep(1)
            return True
        except Exception as e:
            print(f"Error sending text: {e}")
            return False

    def get_gemini_response(self, user_message):
        try:
            print("Asking Gemini...")
            response = model.generate_content(user_message)
            text = response.text.strip()
            print(f"Gemini raw response: {text[:100]}...")
            return text
        except Exception as e:
            print(f"Gemini error: {e}")
            return None

    def parse_gemini_json(self, response_text):
        """Safely parse JSON from Gemini response"""
        try:
            # Remove markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            # Parse JSON
            parsed = json.loads(response_text)
            
            # Ensure all required keys exist with default values
            default_structure = {
                "client_details": {
                    "name": "",
                    "contact": "",
                    "preferences": [],
                    "budget": ""
                },
                "visit_schedule": {
                    "property_id": "",
                    "name": "",
                    "contact": "",
                    "date": "",
                    "time": "",
                    "people_count": ""
                },
                "image_url": {},
                "message": "",
                "message2": "",
                "summary": ""
            }
            
            # Merge with defaults
            for key in default_structure:
                if key not in parsed:
                    parsed[key] = default_structure[key]
            
            return parsed
            
        except json.JSONDecodeError as e:
            print(f"JSON Parse Error: {e}")
            print(f"Response text: {response_text[:200]}")
            return None
        except Exception as e:
            print(f"Error parsing response: {e}")
            return None

    # ==================== LOGGING ====================
    def _load_log(self):
        if os.path.exists(LOG_FILE):
            try:
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Log corrupted. Starting fresh.")
        return {}

    def _save_log(self, log):
        try:
            with open(LOG_FILE, "w", encoding="utf-8") as f:
                json.dump(log, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving log: {e}")

    def log_conversation(self, contact_name, incoming, outgoing, image_sent=False):
        try:
            log = self._load_log()
            if contact_name not in log:
                log[contact_name] = {
                    "first_contact": None,
                    "last_contact": None,
                    "message_count": 0,
                    "chat_history": []
                }

            # Ensure outgoing is serializable
            if isinstance(outgoing, dict):
                outgoing_str = json.dumps(outgoing, ensure_ascii=False)
            else:
                outgoing_str = str(outgoing)

            entry = {
                "timestamp": datetime.now().isoformat(timespec="milliseconds"),
                "incoming": str(incoming),
                "outgoing": outgoing_str,
                "image_sent": image_sent,
                "image_source": "url" if image_sent else "none"
            }

            data = log[contact_name]
            if data["first_contact"] is None:
                data["first_contact"] = entry["timestamp"]
            data["last_contact"] = entry["timestamp"]
            data["message_count"] += 1
            data["chat_history"].append(entry)

            self._save_log(log)
            print(f"Logged [{contact_name}]: {data['message_count']} messages")
        except Exception as e:
            print(f"Error logging conversation: {e}")

    def save_user_data(self, ai_response):
        """Save user data and visit schedule with proper error handling"""
        try:
            # Save client details and summary
            with open("user_data.json", "w", encoding="utf-8") as file:
                user_data = {
                    "client_details": ai_response.get("client_details", {}),
                    "summary": ai_response.get("summary", "")
                }
                json.dump(user_data, file, indent=2, ensure_ascii=False)
            
            # Save visit schedule
            with open("visit_schedule.json", "w", encoding="utf-8") as file:
                json.dump(ai_response.get("visit_schedule", {}), file, indent=2, ensure_ascii=False)
            
            print("User data saved successfully")
            
        except Exception as e:
            print(f"Error saving user data: {e}")

    # ==================== MAIN LOOP ====================
    def run(self, contact_name):
        try:
            data = pd.read_csv("true_data.csv")
            summary = get_property_summary(data)
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return
        
        last_response = {}
        history = []

        self.start()
        if not self.open_chat(contact_name):
            print("Failed to open chat. Exiting...")
            return

        initial = self.get_last_message()
        if initial:
            self.last_message = initial
            print(f"Initial message: {initial}...")
        else:
            print("No messages yet.")

        print("\n" + "="*60)
        print("Bot is RUNNING!")
        print(f"Monitoring: {contact_name}")
        print(f"Image from: {self.image_url}")
        print("Sending: Image + AI Reply")
        print("Press Ctrl+C to stop")
        print("="*60 + "\n")

        try:
            while True:
                current = self.get_last_message()

                if current and current != self.last_message:
                    print(f"\n{'='*60}")
                    print(f"NEW MESSAGE: {current}")
                    print(f"{'='*60}")
                    
                    # Get AI response
                    prompt = system_prompt(summary, str(history), last_response, current, contact_name)
                    gemini_response = self.get_gemini_response(prompt)
                    
                    if not gemini_response:
                        print("Failed to get Gemini response")
                        time.sleep(2)
                        continue
                    
                    # Parse JSON response
                    ai_response = self.parse_gemini_json(gemini_response)
                    
                    if not ai_response:
                        print("Failed to parse JSON, using fallback")
                        self.send_text_message("I'm having trouble processing your request. Could you please repeat that?")
                        time.sleep(2)
                        continue
                    
                    print(f"Parsed AI Response: {json.dumps(ai_response, indent=2)}")
                    
                    # Update history and last response
                    last_response = ai_response
                    history.append({
                        "user": current,
                        "bot_message": ai_response.get("message", ""),
                        "bot_message2": ai_response.get("message2", "")
                    })

                    # Send messages
                    image_sent = False
                    
                    # Send first message
                    if ai_response.get("message") and len(ai_response["message"]) > 0:
                        self.send_text_message(ai_response["message"])

                    # Send images
                    if ai_response.get("image_url") and len(ai_response["image_url"]) > 0:
                        for img_url, caption in ai_response["image_url"].items():
                            if img_url and caption:
                                self.send_image_with_caption(caption, img_url)
                                image_sent = True
                    
                    # Send second message
                    if ai_response.get("message2") and len(ai_response["message2"]) > 0:
                        self.send_text_message(ai_response["message2"])
                    
                    # Save data
                    self.save_user_data(ai_response)
                    
                    # Log conversation
                    self.log_conversation(contact_name, current, ai_response, image_sent)
                    
                    self.last_message = current
                    print(f"{'='*60}\n")

                time.sleep(1)

        except KeyboardInterrupt:
            print("\nBot stopped by user.")
        except Exception as e:
            print(f"Error in main loop: {e}")
            traceback.print_exc()
        finally:
            self.cleanup_temp_image()
            self.driver.quit()
            print("Browser closed.")


# ====================== RUN BOT ======================
if __name__ == "__main__":
    # Install requests if not already
    try:
        import requests
    except ImportError:
        print("Installing requests...")
        os.system("pip install requests")
        import requests

    bot = WhatsAppBot()
    bot.run(CONTACT_NAME)