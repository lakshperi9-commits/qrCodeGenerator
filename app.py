"""
QR Code Generator for Google Drive Files
A Streamlit application that generates QR codes for Google Drive files
and updates them to Google Sheets.
"""

import streamlit as st
import json
import pandas as pd
from datetime import datetime
import io
import zipfile
import os
from dotenv import load_dotenv

from google_auth_helper import (
    get_credentials_from_service_account,
    build_drive_service,
    build_sheets_service,
    list_drive_files,
    list_folders,
    write_to_sheet,
    append_to_sheet,
    get_processed_file_ids,
    download_file,
    update_file
)
from qr_generator import (
    generate_qr_code,
    qr_to_base64,
    qr_to_bytes,
    batch_generate_qr_codes
)
from watermark_utils import add_watermark_to_pdf

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="QR Code Generator",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful UI
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
    
    :root {
        --primary: #6366f1;
        --primary-dark: #4f46e5;
        --accent: #f59e0b;
        --bg-dark: #0f0f1a;
        --bg-card: #1a1a2e;
        --bg-card-hover: #252542;
        --text-primary: #f8fafc;
        --text-secondary: #94a3b8;
        --border: #334155;
        --success: #10b981;
        --error: #ef4444;
    }
    
    .stApp {
        background: linear-gradient(135deg, var(--bg-dark) 0%, #16162a 50%, #1a1a35 100%);
    }
    
    .main-header {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 3rem;
        font-weight: 700;
        background: linear-gradient(135deg, var(--primary) 0%, var(--accent) 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        margin-bottom: 0.5rem;
        letter-spacing: -0.02em;
    }
    
    .sub-header {
        font-family: 'Space Grotesk', sans-serif;
        color: var(--text-secondary);
        text-align: center;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    .card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: all 0.3s ease;
    }
    
    .card:hover {
        background: var(--bg-card-hover);
        border-color: var(--primary);
        transform: translateY(-2px);
        box-shadow: 0 8px 32px rgba(99, 102, 241, 0.15);
    }
    
    .card-title {
        font-family: 'Space Grotesk', sans-serif;
        color: var(--text-primary);
        font-size: 1.25rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }
    
    .qr-container {
        background: white;
        border-radius: 12px;
        padding: 1rem;
        display: inline-block;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }
    
    .stats-card {
        background: linear-gradient(135deg, var(--bg-card) 0%, var(--bg-card-hover) 100%);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.25rem;
        text-align: center;
    }
    
    .stats-number {
        font-family: 'JetBrains Mono', monospace;
        font-size: 2rem;
        font-weight: 600;
        color: var(--primary);
    }
    
    .stats-label {
        font-family: 'Space Grotesk', sans-serif;
        color: var(--text-secondary);
        font-size: 0.9rem;
        margin-top: 0.25rem;
    }
    
    .success-badge {
        background: linear-gradient(135deg, var(--success) 0%, #059669 100%);
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 500;
        display: inline-block;
    }
    
    .file-badge {
        background: var(--bg-card);
        border: 1px solid var(--border);
        padding: 0.25rem 0.75rem;
        border-radius: 6px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.85rem;
        color: var(--accent);
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, var(--bg-dark) 0%, var(--bg-card) 100%);
    }
    
    [data-testid="stSidebar"] .stMarkdown {
        color: var(--text-primary);
    }
    
    /* Button styling */
    .stButton > button {
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 600;
        background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 2rem;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(99, 102, 241, 0.4);
    }
    
    /* Input styling */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > div,
    .stTextArea > div > div > textarea {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 8px;
        color: var(--text-primary);
        font-family: 'JetBrains Mono', monospace;
    }
    
    /* File uploader */
    [data-testid="stFileUploader"] {
        background: var(--bg-card);
        border: 2px dashed var(--border);
        border-radius: 12px;
        padding: 1rem;
    }
    
    [data-testid="stFileUploader"]:hover {
        border-color: var(--primary);
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        font-family: 'Space Grotesk', sans-serif;
        background: var(--bg-card);
        border-radius: 8px;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Animation */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .animate-fade-in {
        animation: fadeIn 0.5s ease-out forwards;
    }
    
    /* Table styling */
    .dataframe {
        font-family: 'JetBrains Mono', monospace !important;
    }
</style>
""", unsafe_allow_html=True)

# File type mappings
PDF_MIME = 'application/pdf'
PPT_MIME = 'application/vnd.ms-powerpoint'
PPTX_MIME = 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
GOOGLE_SLIDES_MIME = 'application/vnd.google-apps.presentation'

FILE_TYPES = {
    'PDF Files': [PDF_MIME],
    'PowerPoint Files': [PPT_MIME, PPTX_MIME, GOOGLE_SLIDES_MIME],
    'All Supported': [PDF_MIME, PPT_MIME, PPTX_MIME, GOOGLE_SLIDES_MIME]
}


def init_session_state():
    """Initialize session state variables."""
    if 'credentials' not in st.session_state:
        st.session_state.credentials = None
    if 'drive_service' not in st.session_state:
        st.session_state.drive_service = None
    if 'sheets_service' not in st.session_state:
        st.session_state.sheets_service = None
    if 'files' not in st.session_state:
        st.session_state.files = []
    if 'generated_qr_codes' not in st.session_state:
        st.session_state.generated_qr_codes = []
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False


def render_header():
    """Render the main header."""
    st.markdown('<h1 class="main-header">📱 QR Code Generator</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Generate QR codes for your Google Drive files and sync to Google Sheets</p>', unsafe_allow_html=True)


def render_sidebar():
    """Render the sidebar with authentication and settings."""
    with st.sidebar:
        st.markdown("### 🔐 Authentication")
        
        # Try to load from Streamlit secrets first (for cloud deployment)
        if not st.session_state.authenticated:
            try:
                if "gcp_service_account" in st.secrets:
                    service_account_info = dict(st.secrets["gcp_service_account"])
                    credentials = get_credentials_from_service_account(service_account_info)
                    st.session_state.credentials = credentials
                    st.session_state.drive_service = build_drive_service(credentials)
                    st.session_state.sheets_service = build_sheets_service(credentials)
                    st.session_state.authenticated = True
                    st.success("✅ Connected via Cloud Secrets!")
            except Exception:
                pass  # Secrets not configured, fall back to file upload
        
        # Service account JSON upload (for local use or if secrets not configured)
        if not st.session_state.authenticated:
            uploaded_file = st.file_uploader(
                "Upload Service Account JSON",
                type=['json'],
                help="Upload your Google Cloud service account credentials JSON file"
            )
            
            if uploaded_file is not None:
                try:
                    service_account_info = json.load(uploaded_file)
                    credentials = get_credentials_from_service_account(service_account_info)
                    st.session_state.credentials = credentials
                    st.session_state.drive_service = build_drive_service(credentials)
                    st.session_state.sheets_service = build_sheets_service(credentials)
                    st.session_state.authenticated = True
                    st.success("✅ Authentication successful!")
                except Exception as e:
                    st.error(f"❌ Authentication failed: {str(e)}")
        else:
            st.success("✅ Authenticated")
        
        st.markdown("---")
        
        # QR Code customization
        st.markdown("### 🎨 QR Code Style")
        
        qr_color = st.color_picker("QR Code Color", "#1a1a2e")
        bg_color = st.color_picker("Background Color", "#ffffff")
        qr_style = st.selectbox("Style", ["rounded", "square"])
        qr_size = st.slider("Size", min_value=5, max_value=20, value=10)
        
        st.session_state.qr_settings = {
            'fill_color': qr_color,
            'back_color': bg_color,
            'style': qr_style,
            'size': qr_size
        }
        
        st.markdown("---")
        
        # Help section
        with st.expander("ℹ️ How to Use"):
            st.markdown("""
            1. **Upload** your Google Cloud service account JSON
            2. **Enter** your Google Drive folder ID
            3. **Select** file types to generate QR codes for
            4. **Generate** QR codes
            5. **Export** to Google Sheets
            
            **Need a service account?**
            - Go to [Google Cloud Console](https://console.cloud.google.com)
            - Create a project and enable Drive & Sheets APIs
            - Create a service account and download JSON key
            - Share your Drive folder with the service account email
            """)


def auto_process_new_files(
    drive_service,
    sheets_service,
    folder_id,
    spreadsheet_id,
    sheet_name,
    file_types,
    only_new,
    watermark_enabled,
    watermark_pos,
    qr_settings
):
    """
    Automatically fetch, generate QR codes, and export to sheets in one operation.
    This is triggered when new files are added and the user clicks 'Auto Process'.
    """
    if not spreadsheet_id:
        st.error("Please configure Spreadsheet ID first")
        return
    
    with st.spinner("🚀 Auto-processing new files..."):
        # Step 1: Fetch files
        st.info("📥 Step 1/3: Fetching files from Google Drive...")
        all_files = list_drive_files(
            drive_service,
            folder_id=folder_id if folder_id else None,
            file_types=file_types
        )
        
        # Filter already processed files
        if only_new:
            processed_ids = get_processed_file_ids(sheets_service, spreadsheet_id, sheet_name)
            files = [f for f in all_files if f['id'] not in processed_ids]
            
            if not files:
                st.success("✅ No new files to process. All files are up to date!")
                return
            
            st.info(f"Found {len(files)} new file(s) to process (skipped {len(all_files) - len(files)} already processed)")
        else:
            files = all_files
        
        if not files:
            st.warning("No files found in the folder")
            return
        
        # Step 2: Generate QR codes
        st.info(f"⚡ Step 2/3: Generating QR codes for {len(files)} file(s)...")
        generated = []
        watermarked_count = 0
        
        progress_bar = st.progress(0)
        
        for i, file in enumerate(files):
            # Get the shareable link
            link = file.get('webViewLink', '')
            if not link:
                link = f"https://drive.google.com/file/d/{file['id']}/view"
            
            # Generate QR code
            qr_img = generate_qr_code(
                link,
                fill_color=qr_settings.get('fill_color', '#1a1a2e'),
                back_color=qr_settings.get('back_color', '#ffffff'),
                style=qr_settings.get('style', 'rounded'),
                size=qr_settings.get('size', 10)
            )
            
            qr_base64 = qr_to_base64(qr_img)
            qr_bytes = qr_to_bytes(qr_img)
            
            # Watermark if enabled
            watermarked = False
            if watermark_enabled and 'pdf' in file.get('mimeType', '').lower():
                try:
                    pdf_bytes = download_file(drive_service, file['id'])
                    if pdf_bytes:
                        watermarked_pdf = add_watermark_to_pdf(
                            pdf_bytes,
                            watermark_text=f"QR: {file['name'][:20]}",
                            qr_image_bytes=qr_bytes,
                            position=watermark_pos,
                            all_pages=False
                        )
                        update_file(drive_service, file['id'], watermarked_pdf, 'application/pdf')
                        watermarked = True
                        watermarked_count += 1
                except Exception as e:
                    pass  # Continue without watermarking
            
            generated.append({
                'name': file['name'],
                'link': link,
                'qr_base64': qr_base64,
                'file_id': file['id'],
                'watermarked': watermarked
            })
            
            progress_bar.progress((i + 1) / len(files))
        
        # Step 3: Export to Sheets
        st.info("📤 Step 3/3: Exporting to Google Sheets...")
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        header = ['File Name', 'Google Drive Link', 'QR Code (Base64)', 'Generated At', 'File ID', 'Watermarked']
        
        rows = []
        for qr_data in generated:
            rows.append([
                qr_data['name'],
                qr_data['link'],
                f"=IMAGE(\"data:image/png;base64,{qr_data['qr_base64']}\")",
                timestamp,
                qr_data['file_id'],
                'Yes' if qr_data.get('watermarked', False) else 'No'
            ])
        
        # Check if sheet has data, append or write
        existing_data = get_processed_file_ids(sheets_service, spreadsheet_id, sheet_name)
        
        if existing_data:
            result = append_to_sheet(sheets_service, spreadsheet_id, sheet_name, rows)
        else:
            result = write_to_sheet(sheets_service, spreadsheet_id, sheet_name, [header] + rows)
        
        if result:
            success_msg = f"✅ Successfully processed {len(generated)} file(s)!"
            if watermarked_count > 0:
                success_msg += f" | 💧 Watermarked {watermarked_count} PDF(s)"
            st.success(success_msg)
            st.balloons()
        else:
            st.error("Failed to export to Google Sheets")


def render_main_content():
    """Render the main content area."""
    if not st.session_state.authenticated:
        # Show welcome message for unauthenticated users
        st.markdown("""
        <div class="card" style="text-align: center; padding: 3rem;">
            <h2 style="color: #f8fafc; margin-bottom: 1rem;">Welcome! 👋</h2>
            <p style="color: #94a3b8; font-size: 1.1rem;">
                To get started, please upload your Google Cloud service account JSON file in the sidebar.
            </p>
            <br>
            <p style="color: #94a3b8;">
                This application will help you:
            </p>
            <ul style="color: #94a3b8; text-align: left; display: inline-block;">
                <li>Connect to your Google Drive</li>
                <li>Generate QR codes for PDF and PPT files</li>
                <li>Export file names and QR codes to Google Sheets</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Main interface for authenticated users
    col1, col2 = st.columns([2, 1])
    
    # Default hardcoded values
    DEFAULT_FOLDER_ID = "1qre4IApPisgp3cHxQDzWW74olZICBcZ2"
    DEFAULT_SPREADSHEET_ID = "1XlkfvF2FiLcpZJkPycrZOH5ukZBaiUuiZbwC_TB5Vl8"
    DEFAULT_SHEET_NAME = "Sheet1"
    
    # Show current configuration summary
    st.markdown("### 📋 Configuration")
    
    config_col1, config_col2, config_col3 = st.columns(3)
    with config_col1:
        st.markdown(f"""
        <div class="stats-card">
            <div class="stats-label">📁 Folder ID</div>
            <div style="font-size: 0.7rem; color: #6366f1; word-break: break-all;">{DEFAULT_FOLDER_ID[:20]}...</div>
        </div>
        """, unsafe_allow_html=True)
    with config_col2:
        st.markdown(f"""
        <div class="stats-card">
            <div class="stats-label">📊 Spreadsheet ID</div>
            <div style="font-size: 0.7rem; color: #6366f1; word-break: break-all;">{DEFAULT_SPREADSHEET_ID[:20]}...</div>
        </div>
        """, unsafe_allow_html=True)
    with config_col3:
        st.markdown(f"""
        <div class="stats-card">
            <div class="stats-label">📑 Sheet Name</div>
            <div style="font-size: 0.9rem; color: #6366f1;">{DEFAULT_SHEET_NAME}</div>
        </div>
        """, unsafe_allow_html=True)
    
    # Expandable section to update settings
    with st.expander("✏️ Click to Update Settings (Optional)"):
        settings_col1, settings_col2 = st.columns(2)
        
        with settings_col1:
            st.markdown("**📁 Google Drive**")
            folder_id_raw = st.text_input(
                "Folder ID",
                value=DEFAULT_FOLDER_ID,
                key="folder_id_input",
                help="Enter the Google Drive folder ID"
            )
        
        with settings_col2:
            st.markdown("**📊 Google Sheets**")
            spreadsheet_id_raw = st.text_input(
                "Spreadsheet ID",
                value=DEFAULT_SPREADSHEET_ID,
                key="spreadsheet_id_input",
                help="Enter the Google Sheets ID"
            )
        
        settings_col3, settings_col4 = st.columns(2)
        
        with settings_col3:
            file_type_choice = st.selectbox(
                "File Types",
                options=list(FILE_TYPES.keys()),
                index=2,
                key="file_type_select"
            )
        
        with settings_col4:
            sheet_name = st.text_input(
                "Sheet Tab Name",
                value=DEFAULT_SHEET_NAME,
                key="sheet_name_input",
                help="Name of the sheet/tab"
            )
    
    # Sanitize inputs
    folder_id = folder_id_raw.strip().rstrip('/') if folder_id_raw else DEFAULT_FOLDER_ID
    spreadsheet_id = spreadsheet_id_raw.strip().rstrip('/') if spreadsheet_id_raw else DEFAULT_SPREADSHEET_ID
    selected_mime_types = FILE_TYPES[file_type_choice]
    
    st.markdown("---")
    
    # Advanced Options
    st.markdown("### ⚙️ Advanced Options")
    col_opt1, col_opt2 = st.columns(2)
    
    with col_opt1:
        only_new_files = st.checkbox(
            "🆕 Only process new files",
            value=True,
            help="Skip files that already have QR codes generated (checks the Google Sheet)"
        )
    
    with col_opt2:
        enable_watermark = st.checkbox(
            "💧 Watermark PDF files",
            value=False,
            help="Add QR code watermark to PDF files (requires Drive write access)"
        )
    
    if enable_watermark:
        watermark_position = st.selectbox(
            "Watermark Position",
            options=["bottom-right", "bottom-left", "top-right", "top-left"],
            index=0
        )
    else:
        watermark_position = "bottom-right"
    
    st.markdown("---")
    
    # Action buttons
    col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
    
    with col1:
        fetch_btn = st.button("🔍 Fetch Files", use_container_width=True)
    
    with col2:
        generate_btn = st.button("⚡ Generate QR Codes", use_container_width=True)
    
    with col3:
        export_btn = st.button("📤 Export to Sheets", use_container_width=True)
    
    with col4:
        auto_process_btn = st.button("🚀 Auto Process All", use_container_width=True, type="primary")
    
    # Auto-process: Fetch + Generate + Export in one click
    if auto_process_btn:
        auto_process_new_files(
            st.session_state.drive_service,
            st.session_state.sheets_service,
            folder_id,
            spreadsheet_id,
            sheet_name,
            selected_mime_types,
            only_new_files,
            enable_watermark,
            watermark_position,
            st.session_state.get('qr_settings', {})
        )
    
    # Fetch files from Drive
    if fetch_btn:
        with st.spinner("Fetching files from Google Drive..."):
            all_files = list_drive_files(
                st.session_state.drive_service,
                folder_id=folder_id if folder_id else None,
                file_types=selected_mime_types
            )
            
            # Filter out already processed files if option is enabled
            if only_new_files and spreadsheet_id:
                processed_ids = get_processed_file_ids(
                    st.session_state.sheets_service,
                    spreadsheet_id,
                    sheet_name
                )
                files = [f for f in all_files if f['id'] not in processed_ids]
                skipped = len(all_files) - len(files)
                
                if skipped > 0:
                    st.info(f"ℹ️ Skipped {skipped} already processed file(s)")
            else:
                files = all_files
            
            st.session_state.files = files
            
            if files:
                st.success(f"✅ Found {len(files)} new file(s) to process")
            else:
                st.warning("No new files found matching the criteria")
    
    # Display fetched files
    if st.session_state.files:
        st.markdown("### 📄 Files Found")
        
        # Create a dataframe for display
        files_df = pd.DataFrame([
            {
                'File Name': f['name'],
                'Type': f['mimeType'].split('.')[-1] if '.' in f['mimeType'] else f['mimeType'].split('/')[-1],
                'ID': f['id'][:20] + '...'
            }
            for f in st.session_state.files
        ])
        
        st.dataframe(files_df, use_container_width=True)
        
        # Stats
        col1, col2, col3 = st.columns(3)
        
        pdf_count = sum(1 for f in st.session_state.files if 'pdf' in f['mimeType'].lower())
        ppt_count = len(st.session_state.files) - pdf_count
        
        with col1:
            st.markdown(f"""
            <div class="stats-card">
                <div class="stats-number">{len(st.session_state.files)}</div>
                <div class="stats-label">Total Files</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="stats-card">
                <div class="stats-number">{pdf_count}</div>
                <div class="stats-label">PDF Files</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="stats-card">
                <div class="stats-number">{ppt_count}</div>
                <div class="stats-label">PPT Files</div>
            </div>
            """, unsafe_allow_html=True)
    
    # Generate QR Codes
    if generate_btn and st.session_state.files:
        with st.spinner("Generating QR codes..."):
            qr_settings = st.session_state.get('qr_settings', {})
            generated = []
            watermarked_count = 0
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            for i, file in enumerate(st.session_state.files):
                status_text.text(f"Processing: {file['name'][:40]}...")
                
                # Get the shareable link
                link = file.get('webViewLink', '')
                if not link:
                    link = f"https://drive.google.com/file/d/{file['id']}/view"
                
                # Generate QR code
                qr_img = generate_qr_code(
                    link,
                    fill_color=qr_settings.get('fill_color', '#1a1a2e'),
                    back_color=qr_settings.get('back_color', '#ffffff'),
                    style=qr_settings.get('style', 'rounded'),
                    size=qr_settings.get('size', 10)
                )
                
                qr_base64 = qr_to_base64(qr_img)
                qr_bytes = qr_to_bytes(qr_img)
                
                # Watermark PDF files if enabled
                watermarked = False
                if enable_watermark and 'pdf' in file.get('mimeType', '').lower():
                    try:
                        status_text.text(f"Watermarking: {file['name'][:40]}...")
                        
                        # Download the PDF
                        pdf_bytes = download_file(
                            st.session_state.drive_service,
                            file['id']
                        )
                        
                        if pdf_bytes:
                            # Add watermark with QR code
                            watermarked_pdf = add_watermark_to_pdf(
                                pdf_bytes,
                                watermark_text=f"QR: {file['name'][:20]}",
                                qr_image_bytes=qr_bytes,
                                position=watermark_position,
                                all_pages=False
                            )
                            
                            # Update the file in Drive
                            update_file(
                                st.session_state.drive_service,
                                file['id'],
                                watermarked_pdf,
                                'application/pdf'
                            )
                            
                            watermarked = True
                            watermarked_count += 1
                    except Exception as e:
                        st.warning(f"⚠️ Could not watermark {file['name']}: {str(e)}")
                
                generated.append({
                    'name': file['name'],
                    'link': link,
                    'qr_image': qr_img,
                    'qr_base64': qr_base64,
                    'qr_bytes': qr_bytes,
                    'file_id': file['id'],
                    'watermarked': watermarked
                })
                
                progress_bar.progress((i + 1) / len(st.session_state.files))
            
            status_text.empty()
            st.session_state.generated_qr_codes = generated
            
            success_msg = f"✅ Generated {len(generated)} QR code(s)"
            if watermarked_count > 0:
                success_msg += f" | 💧 Watermarked {watermarked_count} PDF(s)"
            st.success(success_msg)
    
    # Display generated QR codes
    if st.session_state.generated_qr_codes:
        st.markdown("### 🎯 Generated QR Codes")
        
        # Grid display
        cols = st.columns(3)
        
        for i, qr_data in enumerate(st.session_state.generated_qr_codes):
            with cols[i % 3]:
                st.markdown(f"""
                <div class="card">
                    <div class="card-title">{qr_data['name'][:30]}{'...' if len(qr_data['name']) > 30 else ''}</div>
                </div>
                """, unsafe_allow_html=True)
                
                st.image(qr_data['qr_image'], use_container_width=True)
                
                # Download button for individual QR code
                st.download_button(
                    label="📥 Download",
                    data=qr_data['qr_bytes'],
                    file_name=f"qr_{qr_data['name'].replace(' ', '_')}.png",
                    mime="image/png",
                    key=f"download_{i}"
                )
        
        # Download all as ZIP
        st.markdown("---")
        
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for qr_data in st.session_state.generated_qr_codes:
                filename = f"qr_{qr_data['name'].replace(' ', '_').replace('/', '_')}.png"
                zip_file.writestr(filename, qr_data['qr_bytes'])
        
        st.download_button(
            label="📦 Download All QR Codes (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="qr_codes.zip",
            mime="application/zip"
        )
    
    # Export to Google Sheets
    if export_btn and st.session_state.generated_qr_codes:
        if not spreadsheet_id:
            st.error("Please enter a Spreadsheet ID")
            return
        
        with st.spinner("Exporting to Google Sheets..."):
            try:
                # Prepare data for sheets
                # Header row - includes File ID for tracking processed files
                header = ['File Name', 'Google Drive Link', 'QR Code (Base64)', 'Generated At', 'File ID', 'Watermarked']
                
                # Data rows
                rows = [header]
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                for qr_data in st.session_state.generated_qr_codes:
                    rows.append([
                        qr_data['name'],
                        qr_data['link'],
                        f"=IMAGE(\"data:image/png;base64,{qr_data['qr_base64']}\")",
                        timestamp,
                        qr_data['file_id'],
                        'Yes' if qr_data.get('watermarked', False) else 'No'
                    ])
                
                # Check if we should append or overwrite
                if only_new_files:
                    # Append new records (skip header if sheet already has data)
                    existing_data = get_processed_file_ids(
                        st.session_state.sheets_service,
                        spreadsheet_id,
                        sheet_name
                    )
                    
                    if existing_data:
                        # Sheet has data, append without header
                        result = append_to_sheet(
                            st.session_state.sheets_service,
                            spreadsheet_id,
                            sheet_name,
                            rows[1:]  # Skip header row
                        )
                    else:
                        # Sheet is empty, write with header
                        result = write_to_sheet(
                            st.session_state.sheets_service,
                            spreadsheet_id,
                            sheet_name,
                            rows
                        )
                else:
                    # Overwrite entire sheet
                    result = write_to_sheet(
                        st.session_state.sheets_service,
                        spreadsheet_id,
                        sheet_name,
                        rows
                    )
                
                if result:
                    st.success(f"✅ Successfully exported {len(st.session_state.generated_qr_codes)} records to Google Sheets!")
                    st.balloons()
                else:
                    st.error("Failed to export to Google Sheets. Check your permissions.")
                    
            except Exception as e:
                st.error(f"Error exporting: {str(e)}")


def main():
    """Main application entry point."""
    init_session_state()
    render_header()
    render_sidebar()
    render_main_content()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #64748b; font-size: 0.85rem;">
        Made with ❤️ using Streamlit | QR Code Generator v1.0
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()

