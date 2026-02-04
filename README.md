# 📱 QR Code Generator for Google Drive

A beautiful Streamlit application that generates QR codes for your Google Drive files (PDFs and PowerPoints) and exports them to Google Sheets.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.31+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Features

- 🔐 **Secure Authentication** - Uses Google Cloud service account for API access
- 📁 **Google Drive Integration** - Browse and select files from any folder
- 🎨 **Customizable QR Codes** - Choose colors, styles, and sizes
- 📊 **Google Sheets Export** - Automatically update sheets with file names and QR codes
- 📦 **Bulk Download** - Download all QR codes as a ZIP file
- 🎯 **Beautiful UI** - Modern, dark-themed interface

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- Google Cloud account with a project
- Google Drive API enabled
- Google Sheets API enabled

### Installation

1. **Clone or download this repository**

```bash
cd QRCodes
```

2. **Create a virtual environment (recommended)**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

4. **Run the application**

```bash
streamlit run app.py
```

## 🔧 Google Cloud Setup

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project or select an existing one
3. Note your project ID

### Step 2: Enable APIs

1. Go to **APIs & Services** > **Library**
2. Search for and enable:
   - **Google Drive API**
   - **Google Sheets API**

### Step 3: Create Service Account

1. Go to **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **Service Account**
3. Fill in the service account details
4. Click **Done**

### Step 4: Download Credentials

1. Click on your newly created service account
2. Go to **Keys** tab
3. Click **Add Key** > **Create new key**
4. Select **JSON** format
5. Download and save the JSON file securely

### Step 5: Share Access

1. **For Google Drive:**
   - Open your Google Drive folder
   - Right-click > **Share**
   - Add the service account email (found in the JSON file as `client_email`)
   - Give it **Viewer** access (minimum)

2. **For Google Sheets:**
   - Open your Google Sheet
   - Click **Share**
   - Add the service account email
   - Give it **Editor** access

## 📖 Usage

1. **Start the application**
   ```bash
   streamlit run app.py
   ```

2. **Upload credentials**
   - In the sidebar, upload your service account JSON file

3. **Configure settings**
   - Enter your Google Drive folder ID (optional)
   - Enter your Google Sheets ID
   - Customize QR code appearance

4. **Generate QR codes**
   - Click **Fetch Files** to list files from Drive
   - Click **Generate QR Codes** to create QR codes
   - Click **Export to Sheets** to save to Google Sheets

### Finding IDs

**Google Drive Folder ID:**
```
https://drive.google.com/drive/folders/[FOLDER_ID]
```

**Google Sheets ID:**
```
https://docs.google.com/spreadsheets/d/[SPREADSHEET_ID]/edit
```

## 📁 Project Structure

```
QRCodes/
├── app.py                 # Main Streamlit application
├── google_auth_helper.py  # Google API authentication module
├── qr_generator.py        # QR code generation utilities
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
└── README.md             # This file
```

## 🎨 QR Code Customization

The application supports various QR code styles:

| Option | Description |
|--------|-------------|
| **Color** | Foreground color of the QR code |
| **Background** | Background color |
| **Style** | Rounded or square modules |
| **Size** | Overall size of the QR code |

## 🔒 Security Notes

- **Never commit** your service account JSON to version control
- Add `*.json` to your `.gitignore`
- Use environment variables for sensitive data in production
- Regularly rotate your service account keys

## 🐛 Troubleshooting

### "403 Forbidden" Error
- Make sure you've shared the Drive folder with the service account email
- Verify the APIs are enabled in Google Cloud Console

### "File not found" Error
- Check if the folder ID is correct
- Ensure the service account has access to the folder

### QR codes not showing in Sheets
- Google Sheets has limitations on embedded images
- The QR code data is stored as base64 in a formula
- Some spreadsheet viewers may not render the IMAGE formula

## 📄 License

MIT License - feel free to use this project for personal or commercial purposes.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

Made with ❤️ using Streamlit and Python

