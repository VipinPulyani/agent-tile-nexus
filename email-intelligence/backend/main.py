"""
AI Email Intelligence System - Main FastAPI Application
"""

from fastapi import FastAPI, HTTPException, Depends, status, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
import uuid
import logging
import asyncio

# Import configuration and database
from config.database import database, connect_db, disconnect_db
from config.settings import settings

# Import models
from app.models.user import User, UserCreate, UserInDB
from app.models.email import Email, EmailCreate, EmailResponse, EmailCategory, SentimentType
from app.models.daily_digest import DailyDigest

# Import services
from app.services.encryption_service import EncryptionService
from app.services.ingestion_service import IngestionService
from app.services.processing_service import ProcessingService
from app.services.email_service import EmailService
from app.services.digest_service import DigestService

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Privacy-preserving AI email management system with local processing",
    version=settings.version,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# OAuth2 scheme for authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Initialize services
encryption_service = EncryptionService(settings.encryption_key)
ingestion_service = IngestionService(encryption_service)
processing_service = ProcessingService(encryption_service)
email_service = EmailService(database, encryption_service)
digest_service = DigestService(database, email_service)

# Request/Response models
class Token(BaseModel):
    access_token: str
    token_type: str

class EmailAccountConfig(BaseModel):
    server: str
    port: int
    username: str
    password: str
    use_ssl: bool = True

class EmailFetchRequest(BaseModel):
    account_config: EmailAccountConfig
    folder: str = "INBOX"
    limit: int = 50
    since_days: Optional[int] = None

class ProcessEmailRequest(BaseModel):
    email_id: str

class GenerateReplyRequest(BaseModel):
    email_id: str
    reply_type: str = "professional"  # professional, casual, brief

class QuickRepliesRequest(BaseModel):
    email_id: str

class FilterCreateRequest(BaseModel):
    name: str
    rule_text: str

# Startup and shutdown events
@app.on_event("startup")
async def startup():
    """Connect to database on startup"""
    await connect_db()
    logger.info("AI Email Intelligence System started")

@app.on_event("shutdown")
async def shutdown():
    """Disconnect from database on shutdown"""
    await disconnect_db()
    logger.info("AI Email Intelligence System stopped")

# Authentication functions (simplified for demo)
def get_user(username: str) -> Optional[UserInDB]:
    """Get user by username (simplified implementation)"""
    if username == "demo":
        return UserInDB(
            id="demo-user-id",
            username="demo",
            email="demo@example.com",
            full_name="Demo User",
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            hashed_password="demo-password"  # In production, use proper hashing
        )
    return None

def authenticate_user(username: str, password: str) -> Optional[UserInDB]:
    """Authenticate user (simplified implementation)"""
    user = get_user(username)
    if user and password == "demo":  # In production, verify hashed password
        return user
    return None

async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    """Get current authenticated user"""
    # In production, decode and verify JWT token
    # For demo, we'll use a simple approach
    user = get_user("demo")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return User(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at
    )

# API Routes

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login endpoint to get access token"""
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # In production, generate proper JWT token
    access_token = f"demo-token-{user.username}"
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user

# Email Management Endpoints

@app.post("/api/emails/fetch")
async def fetch_emails(
    request: EmailFetchRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """Fetch emails from IMAP server and store in database"""
    try:
        # Test connection first
        connection_ok = ingestion_service.test_connection(
            request.account_config.server,
            request.account_config.port,
            request.account_config.username,
            request.account_config.password
        )
        
        if not connection_ok:
            raise HTTPException(
                status_code=400,
                detail="Failed to connect to email server. Please check your credentials."
            )
        
        # Connect and fetch emails
        imap = ingestion_service.connect_imap(
            request.account_config.server,
            request.account_config.port,
            request.account_config.username,
            request.account_config.password,
            request.account_config.use_ssl
        )
        
        # Calculate since_date if specified
        since_date = None
        if request.since_days:
            since_date = datetime.now() - timedelta(days=request.since_days)
        
        emails = ingestion_service.fetch_emails(
            imap, 
            request.folder, 
            request.limit,
            since_date
        )
        
        ingestion_service.close_connection(imap)
        
        # Store emails in database
        stored_count = 0
        for email_data in emails:
            try:
                email_create = EmailCreate(
                    user_id=current_user.id,
                    **email_data
                )
                await email_service.create_email(email_create, current_user.id)
                stored_count += 1
            except Exception as e:
                logger.warning(f"Failed to store email: {str(e)}")
                continue
        
        # Schedule background processing
        background_tasks.add_task(process_unprocessed_emails, current_user.id)
        
        return {
            "message": f"Successfully fetched {len(emails)} emails, stored {stored_count}",
            "fetched_count": len(emails),
            "stored_count": stored_count
        }
        
    except Exception as e:
        logger.error(f"Error fetching emails: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/emails", response_model=List[EmailResponse])
async def get_emails(
    limit: int = 50,
    offset: int = 0,
    category: Optional[EmailCategory] = None,
    sentiment: Optional[SentimentType] = None,
    is_read: Optional[bool] = None,
    min_priority: Optional[float] = None,
    current_user: User = Depends(get_current_user)
):
    """Get emails for current user with filtering options"""
    try:
        emails = await email_service.get_emails_by_user(
            current_user.id,
            limit=limit,
            offset=offset,
            category=category,
            sentiment=sentiment,
            is_read=is_read,
            min_priority=min_priority
        )
        return emails
        
    except Exception as e:
        logger.error(f"Error retrieving emails: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve emails")

@app.get("/api/emails/{email_id}", response_model=Email)
async def get_email_by_id(
    email_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get specific email by ID"""
    email = await email_service.get_email_by_id(email_id, current_user.id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    return email

@app.post("/api/emails/{email_id}/process")
async def process_email_by_id(
    email_id: str,
    current_user: User = Depends(get_current_user)
):
    """Process a specific email through AI pipeline"""
    try:
        # Get email
        email = await email_service.get_email_by_id(email_id, current_user.id)
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        
        # Process through AI pipeline
        email_data = {
            "sender": email.sender,
            "subject": email.subject,
            "body": email.body
        }
        
        analysis_result = await processing_service.process_email(email_data, current_user.full_name or "User")
        
        # Update email with analysis results
        update_data = EmailUpdate(
            category=analysis_result.category,
            category_confidence=analysis_result.category_confidence,
            sentiment=analysis_result.sentiment,
            sentiment_score=analysis_result.sentiment_score,
            summary=analysis_result.summary,
            reply_suggestion=analysis_result.reply_suggestion,
            priority_score=analysis_result.priority_score,
            is_processed=True
        )
        
        success = await email_service.update_email(email_id, current_user.id, update_data)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update email")
        
        return {
            "message": "Email processed successfully",
            "analysis": analysis_result.dict()
        }
        
    except Exception as e:
        logger.error(f"Error processing email {email_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/emails/{email_id}/generate-reply")
async def generate_reply(
    email_id: str,
    request: GenerateReplyRequest,
    current_user: User = Depends(get_current_user)
):
    """Generate a suggested reply for an email"""
    try:
        # Get email
        email = await email_service.get_email_by_id(email_id, current_user.id)
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        
        # Generate reply
        reply = await processing_service.reply_agent.generate_reply(
            email.sender,
            email.subject,
            email.body,
            current_user.full_name or "User",
            request.reply_type
        )
        
        return {"reply": reply}
        
    except Exception as e:
        logger.error(f"Error generating reply: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/emails/{email_id}/quick-replies")
async def get_quick_replies(
    email_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get quick reply options for an email"""
    try:
        # Get email
        email = await email_service.get_email_by_id(email_id, current_user.id)
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        
        # Generate quick replies
        email_data = {
            "sender": email.sender,
            "subject": email.subject,
            "body": email.body
        }
        
        quick_replies = await processing_service.generate_quick_replies(email_data)
        
        return {"quick_replies": quick_replies}
        
    except Exception as e:
        logger.error(f"Error generating quick replies: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Daily Digest Endpoints

@app.get("/api/digest/daily", response_model=DailyDigest)
async def get_daily_digest(
    digest_date: Optional[date] = None,
    current_user: User = Depends(get_current_user)
):
    """Get daily digest for a specific date (default: today)"""
    if digest_date is None:
        digest_date = date.today()
    
    # Try to get existing digest
    digest = await digest_service.get_digest_by_date(current_user.id, digest_date)
    
    if not digest:
        # Generate new digest
        digest = await digest_service.generate_daily_digest(current_user.id, digest_date)
        
        if not digest:
            raise HTTPException(
                status_code=404, 
                detail=f"No emails found for {digest_date}"
            )
    
    return digest

@app.post("/api/digest/generate")
async def generate_daily_digest(
    digest_date: Optional[date] = None,
    current_user: User = Depends(get_current_user)
):
    """Generate or regenerate daily digest"""
    if digest_date is None:
        digest_date = date.today()
    
    digest = await digest_service.generate_daily_digest(current_user.id, digest_date)
    
    if not digest:
        raise HTTPException(
            status_code=404,
            detail=f"No emails found for {digest_date}"
        )
    
    return {"message": "Daily digest generated successfully", "digest": digest}

@app.get("/api/digest/recent")
async def get_recent_digests(
    days: int = 7,
    current_user: User = Depends(get_current_user)
):
    """Get recent daily digests"""
    digests = await digest_service.get_recent_digests(current_user.id, days)
    return {"digests": digests}

@app.get("/api/digest/weekly")
async def get_weekly_summary(
    week_start: Optional[date] = None,
    current_user: User = Depends(get_current_user)
):
    """Get weekly email summary"""
    summary = await digest_service.generate_weekly_summary(current_user.id, week_start)
    return summary

# Statistics and Analytics

@app.get("/api/analytics/stats")
async def get_email_statistics(
    days: int = 7,
    current_user: User = Depends(get_current_user)
):
    """Get email statistics for dashboard"""
    stats = await email_service.get_email_statistics(current_user.id, days)
    return stats

@app.get("/api/analytics/dashboard")
async def get_dashboard_data(
    current_user: User = Depends(get_current_user)
):
    """Get comprehensive dashboard data"""
    try:
        # Get various statistics in parallel
        tasks = [
            email_service.get_email_statistics(current_user.id, 7),
            digest_service.get_recent_digests(current_user.id, 7),
            email_service.get_emails_by_user(current_user.id, limit=10, min_priority=0.7)
        ]
        
        stats, recent_digests, priority_emails = await asyncio.gather(*tasks)
        
        return {
            "statistics": stats,
            "recent_digests": recent_digests,
            "priority_emails": priority_emails,
            "last_updated": datetime.utcnow()
        }
        
    except Exception as e:
        logger.error(f"Error getting dashboard data: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to load dashboard data")

# Background task functions

async def process_unprocessed_emails(user_id: str):
    """Background task to process unprocessed emails"""
    try:
        logger.info(f"Processing unprocessed emails for user {user_id}")
        
        # Get unprocessed emails
        unprocessed_emails = await email_service.get_unprocessed_emails(user_id, limit=50)
        
        if not unprocessed_emails:
            logger.info("No unprocessed emails found")
            return
        
        # Process emails in batches
        results = await processing_service.batch_process_emails(
            unprocessed_emails, 
            "User",  # Default user name
            max_concurrent=3
        )
        
        # Update emails with analysis results
        for i, result in enumerate(results):
            if i < len(unprocessed_emails):
                email_id = unprocessed_emails[i]["id"]
                
                update_data = EmailUpdate(
                    category=result.category,
                    category_confidence=result.category_confidence,
                    sentiment=result.sentiment,
                    sentiment_score=result.sentiment_score,
                    summary=result.summary,
                    reply_suggestion=result.reply_suggestion,
                    priority_score=result.priority_score,
                    is_processed=True
                )
                
                await email_service.update_email(email_id, user_id, update_data)
        
        logger.info(f"Processed {len(results)} emails successfully")
        
    except Exception as e:
        logger.error(f"Error in background processing: {str(e)}")

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow(),
        "version": settings.version
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)