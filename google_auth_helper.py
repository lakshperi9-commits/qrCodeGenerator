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
    'https://www.googleapis.com/auth/drive.readonly',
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

