# AI Email Intelligence System

A privacy-preserving, AI-powered email management system that automatically categorizes, analyzes sentiment, generates summaries, and creates daily digests - all running locally with no external API data exposure.

## 🚀 Features

### Core Features (MVP)
- **Email Ingestion**: Fetch emails from Gmail, Outlook, or any IMAP server
- **AI Categorization**: Classify emails into Work, Personal, Urgent, Promotion, Spam, etc.
- **Sentiment Detection**: Analyze emotional tone (Positive, Neutral, Negative)
- **Smart Summarization**: Generate 1-2 sentence summaries for each email
- **Auto-Reply Generation**: Suggest contextually relevant replies
- **Daily Digest**: Automated daily summaries with insights and analytics
- **Web Dashboard**: Modern React interface for email management

### Security & Privacy
- 🔒 **Local Processing**: All AI analysis happens locally using Ollama
- 🔐 **AES-256 Encryption**: Email content encrypted at rest
- 🚫 **No External APIs**: Zero data exposure to third-party services
- 🏠 **On-Premise Ready**: Deploy entirely on your infrastructure

## 🏗️ Architecture

```
Email Providers (IMAP/Gmail) 
    ↓
[Ingestion Service] 
    ↓
[Preprocessing] → Clean text, remove HTML/signatures
    ↓
[AI Pipeline - Local LLM via Ollama]
    ├── Categorization Agent
    ├── Sentiment Agent  
    ├── Summarization Agent
    └── Auto-Reply Agent
    ↓
[PostgreSQL Database - Encrypted Storage]
    ↓
[Daily Digest Engine]
    ↓
[React Dashboard + REST API]
```

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend** | Python, FastAPI |
| **AI/LLM** | Ollama (Mistral 7B Instruct) |
| **Database** | PostgreSQL (with SQLite fallback) |
| **Frontend** | React, TypeScript, Tailwind CSS |
| **Encryption** | AES-256-GCM |
| **Containers** | Docker, Docker Compose |
| **Scheduling** | APScheduler |

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- 8GB+ RAM (for LLM processing)
- 10GB+ disk space

### 1. Clone and Start
```bash
git clone <repository-url>
cd email-intelligence

# Start all services
docker-compose up -d

# Wait for Ollama to download the model (first run only)
docker-compose logs -f ollama
```

### 2. Access the Application
- **Web Dashboard**: http://localhost:3000
- **API Documentation**: http://localhost:8000/docs
- **Default Login**: 
  - Username: `demo`
  - Password: `demo`

### 3. Configure Email Account
1. Go to Settings → Email Accounts
2. Enter your IMAP server details:
   - **Gmail**: `imap.gmail.com:993` (use App Password)
   - **Outlook**: `outlook.office365.com:993`
   - **Custom IMAP**: Your server details
3. Test connection and fetch emails

## 📊 API Endpoints

### Authentication
- `POST /token` - Login and get access token
- `GET /users/me` - Get current user info

### Email Management  
- `POST /api/emails/fetch` - Fetch emails from IMAP
- `GET /api/emails` - List emails with filters
- `GET /api/emails/{id}` - Get email details
- `POST /api/emails/{id}/process` - Process email through AI pipeline
- `POST /api/emails/{id}/generate-reply` - Generate reply suggestions

### Daily Digest
- `GET /api/digest/daily` - Get daily digest
- `POST /api/digest/generate` - Generate new digest
- `GET /api/digest/recent` - Get recent digests

### Analytics
- `GET /api/analytics/stats` - Email statistics
- `GET /api/analytics/dashboard` - Dashboard data

## 🔧 Configuration

### Environment Variables

Create `.env` file in the backend directory:

```env
# Database
DATABASE_URL=postgresql://postgres:password@postgres:5432/email_intelligence

# Security
SECRET_KEY=your-super-secret-key-change-this-in-production
ENCRYPTION_KEY=your-32-byte-base64-encoded-encryption-key

# LLM Settings
OLLAMA_BASE_URL=http://ollama:11434
LLM_MODEL=mistral:instruct
MAX_TOKENS=1000
TEMPERATURE=0.1

# Email Settings (optional defaults)
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
```

### Gmail Setup
1. Enable 2-Factor Authentication
2. Generate App Password:
   - Go to Google Account Settings
   - Security → 2-Step Verification → App passwords
   - Generate password for "Mail"
3. Use your email and the app password (not your regular password)

## 📈 Usage Examples

### Processing Workflow
1. **Fetch Emails**: Configure IMAP and fetch recent emails
2. **AI Analysis**: System automatically processes emails through AI pipeline
3. **Review Results**: Check categorization, sentiment, and summaries
4. **Daily Digest**: Get automated daily insights and statistics
5. **Reply Assistance**: Generate contextual reply suggestions

### Sample AI Analysis
```json
{
  "category": "work",
  "category_confidence": 0.92,
  "sentiment": "neutral", 
  "sentiment_score": 0.65,
  "summary": "Meeting request for project review on Friday 2pm in conference room A",
  "reply_suggestion": "Thank you for the meeting request. I'll be there on Friday at 2pm.",
  "priority_score": 0.75
}
```

## 🔍 Development

### Local Development Setup
```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

# Start Ollama separately
ollama serve
ollama pull mistral:instruct

# Run backend
uvicorn main:app --reload

# Frontend  
cd frontend
npm install
npm start
```

### Database Schema
The system uses PostgreSQL with the following main tables:
- `users` - User accounts
- `emails` - Email storage (encrypted)
- `daily_digests` - Generated daily summaries
- `filters` - AI filter rules
- `email_accounts` - IMAP configurations (encrypted)

### Testing
```bash
# Backend tests
cd backend
pytest

# Frontend tests  
cd frontend
npm test
```

## 🛡️ Security Features

### Data Protection
- **Encryption at Rest**: All email content encrypted using AES-256-GCM
- **Local Processing**: No data sent to external AI services
- **Secure Storage**: Database credentials and email passwords encrypted
- **Access Control**: JWT-based authentication with role management

### Privacy Compliance
- **Data Retention**: Configurable automatic deletion of old emails
- **Audit Logging**: Track all system activities
- **No Telemetry**: Zero data collection or external reporting
- **GDPR Ready**: Built-in data export and deletion capabilities

## 📋 Deployment Options

### Docker Compose (Recommended)
```bash
docker-compose up -d
```

### Kubernetes
```bash
kubectl apply -f helm/email-intelligence/
```

### Manual Installation
See detailed installation guide in `docs/manual-installation.md`

## 🔧 Troubleshooting

### Common Issues

**Ollama Model Download Fails**
```bash
# Manually pull the model
docker exec -it email_intelligence_ollama ollama pull mistral:instruct
```

**Database Connection Issues**
```bash
# Check PostgreSQL logs
docker-compose logs postgres

# Reset database
docker-compose down -v
docker-compose up -d postgres
```

**Email Fetch Fails**
- Verify IMAP settings and credentials
- For Gmail, ensure App Password is used (not regular password)
- Check firewall/network connectivity

## 🎯 Roadmap

### Phase 2 Features
- [ ] AI Filters with natural language rules
- [ ] Task/Todo conversion from emails  
- [ ] Auto-template suggestions
- [ ] Attachment content analysis
- [ ] Advanced analytics dashboard
- [ ] Email tone polishing

### Phase 3 Features
- [ ] Multi-account support
- [ ] Mobile app (React Native)
- [ ] Advanced search with semantic similarity
- [ ] Integration with calendar/CRM systems
- [ ] Custom AI model training

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Ollama** for local LLM inference
- **FastAPI** for the robust API framework
- **React** and **Tailwind CSS** for the modern UI
- **PostgreSQL** for reliable data storage

## 📞 Support

- **Documentation**: Check the `docs/` directory
- **Issues**: Create GitHub issues for bugs/features
- **Discussions**: Use GitHub Discussions for questions

---

**Built with ❤️ for privacy-conscious email management**