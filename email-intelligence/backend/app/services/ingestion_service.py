"""
Email ingestion service for fetching emails from various providers
"""

import imaplib
import email
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
import logging
import re
import hashlib
from config.settings import settings
from .encryption_service import EncryptionService

logger = logging.getLogger(__name__)


class IngestionService:
    """Service for ingesting emails from IMAP servers"""
    
    def __init__(self, encryption_service: EncryptionService):
        self.encryption_service = encryption_service
    
    def connect_imap(
        self, 
        server: str, 
        port: int, 
        username: str, 
        password: str, 
        use_ssl: bool = True
    ) -> imaplib.IMAP4:
        """
        Connect to IMAP server
        
        Args:
            server: IMAP server hostname
            port: IMAP server port
            username: Email username
            password: Email password or app password
            use_ssl: Whether to use SSL connection
            
        Returns:
            IMAP connection object
        """
        try:
            if use_ssl:
                context = ssl.create_default_context()
                imap = imaplib.IMAP4_SSL(server, port, ssl_context=context)
            else:
                imap = imaplib.IMAP4(server, port)
            
            # Login to the server
            imap.login(username, password)
            logger.info(f"Successfully connected to IMAP server {server}")
            
            return imap
            
        except Exception as e:
            logger.error(f"Failed to connect to IMAP server {server}: {str(e)}")
            raise
    
    def fetch_emails(
        self, 
        imap: imaplib.IMAP4, 
        folder: str = "INBOX", 
        limit: int = 50,
        since_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch emails from IMAP server
        
        Args:
            imap: IMAP connection object
            folder: Email folder to fetch from
            limit: Maximum number of emails to fetch
            since_date: Only fetch emails after this date
            
        Returns:
            List of email dictionaries
        """
        try:
            # Select the folder
            imap.select(folder)
            
            # Build search criteria
            search_criteria = "ALL"
            if since_date:
                date_str = since_date.strftime("%d-%b-%Y")
                search_criteria = f'SINCE "{date_str}"'
            
            # Search for emails
            status, messages = imap.search(None, search_criteria)
            
            if status != "OK":
                logger.error(f"Failed to search emails: {status}")
                return []
            
            email_ids = messages[0].split()
            
            # Limit the number of emails
            if limit and len(email_ids) > limit:
                email_ids = email_ids[-limit:]  # Get most recent emails
            
            emails = []
            
            for email_id in email_ids:
                try:
                    email_data = self._fetch_single_email(imap, email_id)
                    if email_data:
                        emails.append(email_data)
                        
                except Exception as e:
                    logger.warning(f"Failed to fetch email {email_id}: {str(e)}")
                    continue
            
            logger.info(f"Successfully fetched {len(emails)} emails from {folder}")
            return emails
            
        except Exception as e:
            logger.error(f"Error fetching emails: {str(e)}")
            return []
    
    def _fetch_single_email(self, imap: imaplib.IMAP4, email_id: bytes) -> Optional[Dict[str, Any]]:
        """
        Fetch a single email by ID
        
        Args:
            imap: IMAP connection object
            email_id: Email ID to fetch
            
        Returns:
            Email data dictionary or None if failed
        """
        try:
            # Fetch the email
            status, msg_data = imap.fetch(email_id, "(RFC822)")
            
            if status != "OK":
                return None
            
            # Parse the email
            raw_email = msg_data[0][1]
            email_message = email.message_from_bytes(raw_email)
            
            # Extract email data
            email_data = self._parse_email_message(email_message)
            
            # Add metadata
            email_data["message_id"] = self._generate_message_id(email_data)
            email_data["raw_size"] = len(raw_email)
            
            return email_data
            
        except Exception as e:
            logger.error(f"Error parsing email {email_id}: {str(e)}")
            return None
    
    def _parse_email_message(self, email_message: email.message.Message) -> Dict[str, Any]:
        """
        Parse email message object into structured data
        
        Args:
            email_message: Email message object
            
        Returns:
            Structured email data dictionary
        """
        # Extract headers
        sender = self._clean_email_address(email_message.get("From", ""))
        recipient = self._clean_email_address(email_message.get("To", ""))
        subject = email_message.get("Subject", "")
        date_str = email_message.get("Date", "")
        
        # Parse date
        received_at = self._parse_email_date(date_str)
        
        # Extract body
        body = self._extract_email_body(email_message)
        
        # Extract attachments
        attachments = self._extract_attachments(email_message)
        
        # Extract headers for metadata
        headers = dict(email_message.items())
        
        # Generate thread ID (simplified)
        thread_id = self._generate_thread_id(subject, sender, recipient)
        
        return {
            "sender": sender,
            "recipient": recipient,
            "subject": subject,
            "body": body,
            "received_at": received_at,
            "thread_id": thread_id,
            "attachments": attachments,
            "headers": headers,
            "is_read": False,
            "is_processed": False
        }
    
    def _extract_email_body(self, email_message: email.message.Message) -> str:
        """
        Extract text body from email message
        
        Args:
            email_message: Email message object
            
        Returns:
            Email body text
        """
        body = ""
        
        if email_message.is_multipart():
            for part in email_message.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                # Skip attachments
                if "attachment" in content_disposition:
                    continue
                
                if content_type == "text/plain":
                    charset = part.get_content_charset() or "utf-8"
                    try:
                        part_body = part.get_payload(decode=True).decode(charset)
                        body += part_body + "\n"
                    except Exception as e:
                        logger.warning(f"Failed to decode email part: {str(e)}")
                        continue
                        
                elif content_type == "text/html" and not body:
                    # Use HTML as fallback if no plain text
                    charset = part.get_content_charset() or "utf-8"
                    try:
                        html_body = part.get_payload(decode=True).decode(charset)
                        body = self._html_to_text(html_body)
                    except Exception as e:
                        logger.warning(f"Failed to decode HTML part: {str(e)}")
                        continue
        else:
            # Single part message
            content_type = email_message.get_content_type()
            charset = email_message.get_content_charset() or "utf-8"
            
            try:
                if content_type == "text/plain":
                    body = email_message.get_payload(decode=True).decode(charset)
                elif content_type == "text/html":
                    html_body = email_message.get_payload(decode=True).decode(charset)
                    body = self._html_to_text(html_body)
            except Exception as e:
                logger.warning(f"Failed to decode email body: {str(e)}")
                body = "Failed to decode email content"
        
        return body.strip()
    
    def _extract_attachments(self, email_message: email.message.Message) -> List[Dict[str, Any]]:
        """
        Extract attachment metadata from email
        
        Args:
            email_message: Email message object
            
        Returns:
            List of attachment metadata dictionaries
        """
        attachments = []
        
        if email_message.is_multipart():
            for part in email_message.walk():
                content_disposition = str(part.get("Content-Disposition"))
                
                if "attachment" in content_disposition:
                    filename = part.get_filename()
                    if filename:
                        attachments.append({
                            "filename": filename,
                            "content_type": part.get_content_type(),
                            "size": len(part.get_payload(decode=True) or b""),
                            "content_id": part.get("Content-ID")
                        })
        
        return attachments
    
    def _clean_email_address(self, email_addr: str) -> str:
        """Clean and extract email address from header"""
        if not email_addr:
            return ""
        
        # Extract email from "Name <email@domain.com>" format
        match = re.search(r'<([^>]+)>', email_addr)
        if match:
            return match.group(1).strip()
        
        # Return as-is if already clean
        return email_addr.strip()
    
    def _parse_email_date(self, date_str: str) -> datetime:
        """Parse email date string to datetime object"""
        if not date_str:
            return datetime.now(timezone.utc)
        
        try:
            # Parse email date format
            from email.utils import parsedate_to_datetime
            return parsedate_to_datetime(date_str)
        except Exception:
            # Fallback to current time
            return datetime.now(timezone.utc)
    
    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text"""
        try:
            # Simple HTML to text conversion
            import re
            
            # Remove HTML tags
            text = re.sub(r'<[^>]+>', '', html)
            
            # Decode HTML entities
            import html as html_module
            text = html_module.unescape(text)
            
            # Clean up whitespace
            text = re.sub(r'\s+', ' ', text)
            
            return text.strip()
            
        except Exception as e:
            logger.warning(f"Failed to convert HTML to text: {str(e)}")
            return html
    
    def _generate_message_id(self, email_data: Dict[str, Any]) -> str:
        """Generate unique message ID for email"""
        # Create hash from sender, subject, and timestamp
        content = f"{email_data['sender']}{email_data['subject']}{email_data['received_at']}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _generate_thread_id(self, subject: str, sender: str, recipient: str) -> str:
        """Generate thread ID for email grouping"""
        # Clean subject (remove Re:, Fwd:, etc.)
        clean_subject = re.sub(r'^(Re:|Fwd?:|RE:|FWD?:)\s*', '', subject, flags=re.IGNORECASE)
        
        # Create hash from cleaned subject and participants
        participants = sorted([sender, recipient])
        content = f"{clean_subject}{''.join(participants)}"
        return hashlib.md5(content.encode()).hexdigest()[:16]
    
    def close_connection(self, imap: imaplib.IMAP4):
        """Close IMAP connection"""
        try:
            imap.close()
            imap.logout()
            logger.info("IMAP connection closed")
        except Exception as e:
            logger.warning(f"Error closing IMAP connection: {str(e)}")
    
    def test_connection(self, server: str, port: int, username: str, password: str) -> bool:
        """
        Test IMAP connection without fetching emails
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            imap = self.connect_imap(server, port, username, password)
            self.close_connection(imap)
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False