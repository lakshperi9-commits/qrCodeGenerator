"""
Google API Authentication Helper
Handles authentication for Google Drive and Google Sheets APIs
"""

import os
import json
import streamlit as st
from google.oauth2.credentials import Credentials
from google.oauth2 import service_account
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Scopes required for Drive and Sheets access
SCOPES = [
    'https://www.googleapis.com/auth/drive',  # Full drive access for watermarking
    'https://www.googleapis.com/auth/spreadsheets'
]


def get_credentials_from_service_account(service_account_info: dict) -> Credentials:
    """
    Create credentials from service account info (JSON content).
    """
    credentials = service_account.Credentials.from_service_account_info(
        service_account_info,
        scopes=SCOPES
    )
    return credentials


def get_credentials_from_file(credentials_path: str) -> Credentials:
    """
    Create credentials from a service account JSON file.
    """
    credentials = service_account.Credentials.from_service_account_file(
        credentials_path,
        scopes=SCOPES
    )
    return credentials


def build_drive_service(credentials: Credentials):
    """
    Build and return Google Drive API service.
    """
    return build('drive', 'v3', credentials=credentials)


def build_sheets_service(credentials: Credentials):
    """
    Build and return Google Sheets API service.
    """
    return build('sheets', 'v4', credentials=credentials)


def list_drive_files(service, folder_id: str = None, file_types: list = None):
    """
    List files from Google Drive.
    
    Args:
        service: Google Drive API service
        folder_id: Optional folder ID to list files from
        file_types: List of MIME types to filter (e.g., ['application/pdf', 'application/vnd.ms-powerpoint'])
    
    Returns:
        List of file dictionaries with id, name, mimeType, and webViewLink
    """
    try:
        query_parts = []
        
        # Filter by folder if specified
        if folder_id:
            query_parts.append(f"'{folder_id}' in parents")
        
        # Filter by file types if specified
        if file_types:
            type_queries = [f"mimeType='{ft}'" for ft in file_types]
            query_parts.append(f"({' or '.join(type_queries)})")
        
        # Exclude trashed files
        query_parts.append("trashed=false")
        
        query = " and ".join(query_parts) if query_parts else None
        
        results = service.files().list(
            q=query,
            pageSize=100,
            fields="nextPageToken, files(id, name, mimeType, webViewLink, webContentLink)",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True
        ).execute()
        
        files = results.get('files', [])
        return files
    
    except HttpError as error:
        st.error(f"Error listing files: {error}")
        return []


def list_folders(service, parent_folder_id: str = None):
    """
    List folders from Google Drive.
    """
    try:
        query_parts = ["mimeType='application/vnd.google-apps.folder'", "trashed=false"]
        
        if parent_folder_id:
            query_parts.append(f"'{parent_folder_id}' in parents")
        
        query = " and ".join(query_parts)
        
        results = service.files().list(
            q=query,
            pageSize=100,
            fields="files(id, name)",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True
        ).execute()
        
        return results.get('files', [])
    
    except HttpError as error:
        st.error(f"Error listing folders: {error}")
        return []


def get_file_share_link(service, file_id: str) -> str:
    """
    Get or create a shareable link for a file.
    """
    try:
        file = service.files().get(
            fileId=file_id,
            fields='webViewLink',
            supportsAllDrives=True
        ).execute()
        return file.get('webViewLink', '')
    except HttpError as error:
        st.error(f"Error getting file link: {error}")
        return ""


def append_to_sheet(sheets_service, spreadsheet_id: str, sheet_name: str, values: list):
    """
    Append rows to a Google Sheet.
    
    Args:
        sheets_service: Google Sheets API service
        spreadsheet_id: ID of the spreadsheet
        sheet_name: Name of the sheet/tab
        values: List of rows to append (each row is a list of values)
    """
    try:
        body = {'values': values}
        result = sheets_service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=f"{sheet_name}!A:Z",
            valueInputOption='USER_ENTERED',
            insertDataOption='INSERT_ROWS',
            body=body
        ).execute()
        return result
    except HttpError as error:
        st.error(f"Error appending to sheet: {error}")
        return None


def clear_sheet(sheets_service, spreadsheet_id: str, sheet_name: str):
    """
    Clear all data from a sheet.
    """
    try:
        sheets_service.spreadsheets().values().clear(
            spreadsheetId=spreadsheet_id,
            range=f"{sheet_name}!A:Z",
            body={}
        ).execute()
        return True
    except HttpError as error:
        st.error(f"Error clearing sheet: {error}")
        return False


def write_to_sheet(sheets_service, spreadsheet_id: str, sheet_name: str, values: list):
    """
    Write values to a Google Sheet (overwrites existing data).
    """
    try:
        body = {'values': values}
        result = sheets_service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"{sheet_name}!A1",
            valueInputOption='USER_ENTERED',
            body=body
        ).execute()
        return result
    except HttpError as error:
        st.error(f"Error writing to sheet: {error}")
        return None


def read_sheet_data(sheets_service, spreadsheet_id: str, sheet_name: str) -> list:
    """
    Read all data from a Google Sheet.
    
    Returns:
        List of rows (each row is a list of cell values)
    """
    try:
        result = sheets_service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=f"{sheet_name}!A:Z"
        ).execute()
        return result.get('values', [])
    except HttpError as error:
        # Sheet might not exist yet, that's okay
        return []


def get_processed_file_ids(sheets_service, spreadsheet_id: str, sheet_name: str) -> set:
    """
    Get set of file IDs that have already been processed.
    Assumes file ID is stored in a column (looks for 'File ID' header or uses column E).
    """
    try:
        data = read_sheet_data(sheets_service, spreadsheet_id, sheet_name)
        if not data:
            return set()
        
        # Find File ID column index
        header = data[0] if data else []
        file_id_col = None
        
        for i, col in enumerate(header):
            if 'file id' in col.lower() or 'fileid' in col.lower():
                file_id_col = i
                break
        
        # If no File ID column found, return empty set
        if file_id_col is None:
            return set()
        
        # Extract file IDs from data rows
        processed_ids = set()
        for row in data[1:]:  # Skip header
            if len(row) > file_id_col and row[file_id_col]:
                processed_ids.add(row[file_id_col])
        
        return processed_ids
    
    except Exception:
        return set()


def download_file(drive_service, file_id: str, mime_type: str = None) -> bytes:
    """
    Download a file from Google Drive.
    
    Args:
        drive_service: Google Drive API service
        file_id: ID of the file to download
        mime_type: For Google Docs, specify export mime type
    
    Returns:
        File content as bytes
    """
    try:
        from googleapiclient.http import MediaIoBaseDownload
        import io
        
        # Check if it's a Google Docs file that needs export
        file_metadata = drive_service.files().get(
            fileId=file_id,
            fields='mimeType',
            supportsAllDrives=True
        ).execute()
        
        file_mime = file_metadata.get('mimeType', '')
        
        # Google Slides - export as PDF
        if 'google-apps.presentation' in file_mime:
            request = drive_service.files().export_media(
                fileId=file_id,
                mimeType='application/pdf'
            )
        else:
            # Regular file - download directly
            request = drive_service.files().get_media(
                fileId=file_id,
                supportsAllDrives=True
            )
        
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        
        done = False
        while not done:
            status, done = downloader.next_chunk()
        
        buffer.seek(0)
        return buffer.getvalue()
    
    except HttpError as error:
        st.error(f"Error downloading file: {error}")
        return None


def upload_file(drive_service, file_name: str, file_bytes: bytes, 
                mime_type: str, folder_id: str = None, 
                description: str = None) -> dict:
    """
    Upload a file to Google Drive.
    
    Args:
        drive_service: Google Drive API service
        file_name: Name for the uploaded file
        file_bytes: File content as bytes
        mime_type: MIME type of the file
        folder_id: Optional folder ID to upload to
        description: Optional file description
    
    Returns:
        File metadata dict with id and webViewLink
    """
    try:
        from googleapiclient.http import MediaIoBaseUpload
        import io
        
        file_metadata = {'name': file_name}
        
        if folder_id:
            file_metadata['parents'] = [folder_id]
        
        if description:
            file_metadata['description'] = description
        
        media = MediaIoBaseUpload(
            io.BytesIO(file_bytes),
            mimetype=mime_type,
            resumable=True
        )
        
        file = drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, webViewLink',
            supportsAllDrives=True
        ).execute()
        
        return file
    
    except HttpError as error:
        st.error(f"Error uploading file: {error}")
        return None


def update_file(drive_service, file_id: str, file_bytes: bytes, mime_type: str) -> dict:
    """
    Update an existing file in Google Drive with new content.
    
    Args:
        drive_service: Google Drive API service
        file_id: ID of the file to update
        file_bytes: New file content as bytes
        mime_type: MIME type of the file
    
    Returns:
        Updated file metadata
    """
    try:
        from googleapiclient.http import MediaIoBaseUpload
        import io
        
        media = MediaIoBaseUpload(
            io.BytesIO(file_bytes),
            mimetype=mime_type,
            resumable=True
        )
        
        file = drive_service.files().update(
            fileId=file_id,
            media_body=media,
            fields='id, webViewLink',
            supportsAllDrives=True
        ).execute()
        
        return file
    
    except HttpError as error:
        st.error(f"Error updating file: {error}")
        return None

