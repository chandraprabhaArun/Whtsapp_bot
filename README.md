# 🏠 WhatsApp AI Property Assistant
### Agentic GenAI Bot for Real Estate — Powered by Gemini AI & Selenium

![Python](https://img.shields.io/badge/Python-3.8+-blue?style=flat-square&logo=python)
![Gemini AI](https://img.shields.io/badge/Gemini-2.5--flash-orange?style=flat-square&logo=google)
![Selenium](https://img.shields.io/badge/Selenium-Automation-green?style=flat-square&logo=selenium)
![WhatsApp](https://img.shields.io/badge/WhatsApp-Bot-25D366?style=flat-square&logo=whatsapp)
![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)

> **WhatsApp AI Property Assistant** is a fully autonomous, agentic AI bot that operates directly inside WhatsApp Web. It acts as *Anna* — a warm, human-like Pune property agent from PropertyPro — engaging real clients in natural conversation, recommending properties, sending property images, and scheduling site visits, all powered by Google's Gemini 2.5 Flash model.

---

## 📌 Table of Contents
- [Overview](#overview)
- [How It Works](#how-it-works)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Agent Persona](#agent-persona)
- [Data & Logging](#data--logging)
- [Important Notes](#important-notes)
- [Future Scope](#future-scope)
- [Author](#author)

---

## 🧠 Overview

This project is a full **Agentic AI system** that:

1. Opens WhatsApp Web using Selenium and Chrome automation
2. Monitors an incoming chat in real time
3. Feeds each new message to **Google Gemini 2.5 Flash** along with full property data and conversation history
4. Receives a structured JSON response with messages, image URLs, client details, and visit schedules
5. Sends the reply back — text messages and property images — directly through WhatsApp Web
6. Logs every interaction and saves client data and visit bookings to JSON files

The bot is fully autonomous once started. No human intervention is needed between messages.

---

## ⚙️ How It Works

```
Client sends WhatsApp message
         ↓
Selenium reads the message from WhatsApp Web
         ↓
Bot builds a prompt: system instructions + property DB + conversation history + new message
         ↓
Gemini 2.5 Flash generates a structured JSON response
         ↓
Bot parses the JSON:
  → Sends text message(s)
  → Downloads & sends property images with captions
  → Saves client details & visit schedule
  → Logs the conversation
         ↓
Bot waits for the next message (continuous loop)
```

---

## ✨ Features

| Feature | Description |
|---|---|
| 💬 **Natural Conversation** | Responds like a real human agent — short sentences, no emojis, warm tone |
| 🤖 **Gemini AI Brain** | Powered by Gemini 2.5 Flash for intelligent, context-aware responses |
| 🏘️ **Property Recommendations** | Recommends max 2 properties per reply based on client budget and preferences |
| 🖼️ **Auto Image Sending** | Downloads property images from URLs and sends them with captions via WhatsApp |
| 📅 **Visit Scheduling** | Collects exact visit date, time, and party size and saves to `visit_schedule.json` |
| 🗣️ **Conversation Memory** | Maintains full conversation history per session for context-aware replies |
| 📋 **Client Profiling** | Extracts and stores client name, budget, preferences, and contact details |
| 📝 **Conversation Logging** | Logs every message exchange with timestamps to `whatsapp_chat_log.json` |
| 🔄 **Session Persistence** | Saves WhatsApp session so QR scan is only needed once |
| 🛡️ **Robust Error Handling** | Graceful fallbacks for Chrome errors, JSON parse failures, and network issues |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   WhatsApp Web (Chrome)                  │
│              Selenium reads & sends messages             │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│                   WhatsAppBot (bot7.py)                  │
│  - Message monitoring loop                               │
│  - Prompt construction (system + history + property DB)  │
│  - JSON response parsing                                 │
│  - Image download & sending                              │
│  - Logging & data persistence                            │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│              Google Gemini 2.5 Flash API                 │
│   Returns structured JSON: message, image URLs,          │
│   client details, visit schedule, summary                │
└─────────────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│                  Property Database (CSV)                 │
│   true_data.csv — property type, price, location,        │
│   BHK, amenities (school, hospital, gym, etc.)           │
└─────────────────────────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.8+ |
| AI Model | Google Gemini 2.5 Flash (`google-generativeai`) |
| Browser Automation | Selenium + ChromeDriver |
| ChromeDriver Management | `webdriver-manager` |
| Data Handling | Pandas (CSV property database) |
| Image Delivery | `requests` (downloads from URL and sends via WhatsApp) |
| Storage | JSON files (logs, client data, visit schedules) |
| Session Persistence | Chrome user profile (`whatsapp_session/`) |

---

## ⚙️ Installation

```bash
# 1. Clone the repository
git clone https://github.com/chandraprabhaArun/WhatsApp-AI-Property-Assistant-Agentic-GenAI-Project-.git
cd WhatsApp-AI-Property-Assistant-Agentic-GenAI-Project-

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install google-generativeai selenium webdriver-manager pandas requests
```

Also make sure **Google Chrome** is installed on your machine.

---

## 🔧 Configuration

Open `bot7.py` and update these values at the top:

```python
GEMINI_API_KEY = "your-gemini-api-key-here"   # Get from Google AI Studio
CONTACT_NAME   = "Chatbot"                      # WhatsApp contact name to monitor
IMAGE_URL      = "https://your-image-url.jpg"  # Default fallback image URL
```

**Getting a Gemini API key:**
1. Go to [https://aistudio.google.com](https://aistudio.google.com)
2. Sign in with your Google account
3. Click **Get API Key** → Create API key
4. Paste it into `GEMINI_API_KEY`

---

## 🚀 Usage

```bash
# Run the bot
python bot7.py
```

**First run:**
- Chrome will open WhatsApp Web
- Scan the QR code with your phone
- The session is saved — you won't need to scan again next time

**Once logged in:**
- The bot automatically opens the chat with `CONTACT_NAME`
- It monitors for new messages and replies in real time
- Press `Ctrl+C` to stop the bot safely

**Testing Chrome setup:**
```bash
python bot8.py   # Verifies Chrome is working correctly
```

---

## 📁 Project Structure

```
WhatsApp-AI-Property-Assistant-Agentic-GenAI-Project-/
│
├── 🐍 bot7.py                    # Main bot — full WhatsApp agent
├── 🐍 bot8.py                    # Chrome driver test script
│
├── 📊 true_data.csv              # Property database (add your own)
│
├── 📁 whatsapp_session/          # Chrome session (auto-created, saves QR login)
│
├── 📄 whatsapp_chat_log.json     # Auto-generated conversation logs
├── 📄 user_data.json             # Auto-generated client profile data
├── 📄 visit_schedule.json        # Auto-generated property visit bookings
│
└── 🖼️ temp_image.jpg             # Temporary image file (auto-deleted after sending)
```

---

## 🤖 Agent Persona

The bot is prompted to act as **Anna**, a property agent with a specific personality:

- Warm, soft-spoken, and professional
- Speaks naturally with short sentences — no emojis
- Asks **one clarifying question at a time**
- Recommends **max 2 properties** per reply
- Prices shown as **₹X Lakhs**
- Collects name → preferences → budget → schedules visit
- Shares property images when client shows interest
- Highlights nearby amenities (schools, hospitals, malls, gyms)
- Confirms exact dates (never "tomorrow" or "next week")
- Formats messages using WhatsApp markdown (`*bold*`, `_italic_`, `- bullets`)

---

## 📊 Property Database Format

The bot reads from `true_data.csv`. Your CSV should include columns like:

| Column | Description |
|---|---|
| `property_type` | Apartment, Villa, Plot, etc. |
| `price_amount` | Price in Lakhs |
| `location_city` | City name |
| `location_area` | Area/neighbourhood |
| `bedrooms` | Number of BHK |
| `school_nearby` | Boolean (0/1) |
| `hospital_nearby` | Boolean (0/1) |
| `gym` | Boolean (0/1) |

---

## 💾 Data & Logging

The bot automatically saves three JSON files:

**`whatsapp_chat_log.json`** — Full conversation history per contact:
```json
{
  "Chatbot": {
    "first_contact": "2025-01-01T10:00:00",
    "message_count": 12,
    "chat_history": [...]
  }
}
```

**`user_data.json`** — Client profile extracted by AI:
```json
{
  "client_details": { "name": "Ravi", "budget": "60 Lakhs", "preferences": ["2BHK", "Baner"] },
  "summary": "Client looking for 2BHK in Baner under 60L, prefers school nearby"
}
```

**`visit_schedule.json`** — Booked site visit:
```json
{
  "property_id": "P001",
  "name": "Ravi Sharma",
  "date": "15th November 2025",
  "time": "11:00 AM",
  "people_count": "2"
}
```

---

## ⚠️ Important Notes

- **WhatsApp Terms of Service** — Automating WhatsApp may violate their ToS. Use this for personal, research, or demo purposes only.
- **Keep your API key private** — Never commit `GEMINI_API_KEY` to a public repo. Use environment variables in production.
- **Chrome must be installed** — The bot uses your local Chrome browser. Run `bot8.py` to verify it works.
- **Session folder** — The `whatsapp_session/` folder stores your WhatsApp login. Don't delete it unless you want to re-scan the QR code.
- **One contact at a time** — The current implementation monitors a single WhatsApp contact.

---

## 🔮 Future Scope

- 🔁 **Multi-contact support** — Monitor and respond to multiple clients simultaneously
- 📊 **Admin Dashboard** — Streamlit dashboard to view all leads, visits, and conversations
- 🌐 **WhatsApp Business API** — Migrate to official API for production use
- 🗃️ **Database Integration** — Replace CSV with PostgreSQL or MongoDB for scalable property data
- 📍 **Location Sharing** — Send property map links via WhatsApp
- 🔔 **Visit Reminders** — Auto-send reminders before scheduled property visits
- 🌍 **Multi-language Support** — Respond in Hindi, Marathi, or other regional languages

---

## 👤 Author

**Chandraprabha Arun**
- GitHub: [@chandraprabhaArun](https://github.com/chandraprabhaArun)

---

## 📄 License

This project is licensed under the MIT License.

---

<p align="center">Built with ❤️ — An agentic AI that closes real estate deals on WhatsApp</p>
