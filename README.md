# Commission Statement Extraction System

AI-powered system for extracting and processing insurance commission statements with multi-carrier support and automated multi-row data extraction.

## Features

- **Generic Field Mapping**: One-time setup per carrier using GPT-4o-mini for intelligent field detection
- **Multi-Row Data Extraction**: Automatically extracts all commission rows from statements, skipping summary/total rows
- **Smart Table Processing**: Identifies and processes commission data tables while filtering out irrelevant information
- **Database Persistence**: SQLAlchemy-based data storage with proper type conversion and validation
- **React Frontend**: Material-UI based interface for data review and management
- **Carrier Management**: Configure different insurance carriers with unique document formats
- **Error Handling**: Comprehensive error handling and validation throughout the extraction pipeline

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, Python 3.8+
- **Frontend**: React, Material-UI, JavaScript
- **AI/ML**: OpenAI GPT-4o-mini for field mapping, Landing AI for document processing
- **Database**: SQLite (easily configurable for PostgreSQL/MySQL)
- **Authentication**: JWT token-based authentication

## System Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   React UI      │    │   FastAPI        │    │   PostgreSQL    │
│   (Frontend)    │◄──►│   (Backend)      │◄──►│   (Database)    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌──────────────────┐
                       │   External APIs  │
                       │  - Landing AI    │
                       │  - OpenAI GPT    │
                       └──────────────────┘
```

## Data Flow

1. **Upload**: User uploads a commission statement PDF
2. **Processing**: System sends PDF to Landing AI API for structured extraction
3. **Analysis**: If new carrier format, LLM analyzes the extracted data and suggests field mappings
4. **Mapping**: User reviews and confirms field mappings via UI
5. **Storage**: System saves the mapping configuration for future use
6. **Extraction**: For subsequent uploads, system automatically extracts data using saved mappings
7. **Ingestion**: Validated data is inserted into the database

## Database Schema

The system focuses on three core required fields:

```sql
-- Commission Statements (final extracted data)
CREATE TABLE commission_statements (
    id SERIAL PRIMARY KEY,
    extraction_id VARCHAR NOT NULL,
    policy_number VARCHAR NOT NULL,
    commission_amount DECIMAL(10,2) NOT NULL,
    statement_date DATE NOT NULL,
    carrier_id VARCHAR,
    raw_data JSONB,
    created_by VARCHAR NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Carrier Mappings (field mapping configurations)
CREATE TABLE carrier_mappings (
    id SERIAL PRIMARY KEY,
    carrier_id VARCHAR UNIQUE NOT NULL,
    carrier_name VARCHAR,
    mappings JSONB NOT NULL,
    created_by VARCHAR NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Extractions (PDF processing records)
CREATE TABLE extractions (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR NOT NULL,
    filename VARCHAR NOT NULL,
    file_path VARCHAR NOT NULL,
    landingai_response JSONB NOT NULL,
    status VARCHAR DEFAULT 'processing',
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Setup Instructions

### Prerequisites

- Python 3.8+ with pip
- Node.js 16+ with npm
- PostgreSQL (optional, SQLite works for development)
- Landing AI API account
- OpenAI API account

### Backend Setup

1. **Clone and navigate to the project**:
   ```bash
   git clone <repository-url>
   cd commission-statement-system
   ```

2. **Set up Python virtual environment**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env file with your API keys and database configuration
   ```

4. **Initialize database**:
   ```bash
   # For SQLite (development)
   python -c "from models.database import engine, Base; Base.metadata.create_all(bind=engine)"
   
   # For PostgreSQL (production)
   # First create the database, then run the above command
   ```

5. **Start the backend server**:
   ```bash
   python main.py
   # Server will start on http://localhost:8000
   ```

### Frontend Setup

1. **Install dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Start the development server**:
   ```bash
   npm start
   # Frontend will start on http://localhost:3000
   ```

### Environment Variables

Create a `.env` file in the project root with the following variables:

```env
# Database
DATABASE_URL=sqlite:///./commission_statements.db

# Authentication
JWT_SECRET_KEY=your-super-secret-key

# APIs
LANDINGAI_API_KEY=your-landing-ai-key
OPENAI_API_KEY=your-openai-key

# File uploads
MAX_FILE_SIZE=52428800
UPLOAD_DIR=uploads
```

## API Endpoints

### Core Workflow Endpoints

- `POST /upload-statement` - Upload and process PDF with Landing AI
- `GET /suggest-mappings/{extraction_id}` - Get LLM-suggested field mappings
- `POST /confirm-mappings` - Save confirmed field mappings
- `GET /extract-data/{extraction_id}` - Extract data using saved mappings
- `POST /ingest-data` - Save extracted data to database

### Management Endpoints

- `GET /extractions` - List all user extractions
- `GET /carriers` - List configured carriers and mappings

## Usage Guide

### First Time Setup (New Carrier)

1. **Upload PDF**: Navigate to the upload page and drop your commission statement PDF
2. **Review Mappings**: System will analyze the document and suggest field mappings
3. **Confirm Mappings**: Review the suggestions and select the correct fields for each database column:
   - Policy Number: Insurance policy identifier
   - Commission Amount: Monetary commission value
   - Statement Date: Date of the commission statement
4. **Save Configuration**: Confirm the mappings to save for future documents from this carrier

### Subsequent Processing (Existing Carrier)

1. **Upload PDF**: Upload another document from the same carrier
2. **Automatic Processing**: System recognizes the carrier and automatically extracts data
3. **Review Results**: Check the extracted values for accuracy
4. **Save to Database**: Confirm and save the data

## LLM Integration

The system uses OpenAI's GPT-3.5 Turbo to analyze extracted document content and suggest appropriate field mappings. The LLM prompt includes:

- Full Landing AI JSON response
- Available field options detected in the document
- Target database schema requirements
- Confidence scoring for each mapping suggestion

## Error Handling

- **File Validation**: PDF type and size validation
- **API Failures**: Graceful handling of Landing AI and OpenAI API errors
- **Data Validation**: Required field validation before database insertion
- **Mapping Conflicts**: Detection and resolution of ambiguous field mappings

## Security Features

- JWT-based authentication
- File type and size validation
- Input sanitization
- API key protection via environment variables
- Audit logging for all operations

## Development

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### Database Migrations

For schema changes, use Alembic (already included in requirements):

```bash
cd backend
alembic init migrations
alembic revision --autogenerate -m "Description"
alembic upgrade head
```

## Production Deployment

### Using Docker (Recommended)

```bash
# Build and run with docker-compose
docker-compose up --build -d
```

### Manual Deployment

1. Use PostgreSQL instead of SQLite
2. Set production environment variables
3. Configure proper CORS origins
4. Use a production WSGI server (gunicorn)
5. Set up reverse proxy (nginx)
6. Configure SSL certificates

## Monitoring and Maintenance

- Monitor API usage for Landing AI and OpenAI
- Regular database backups
- Log file rotation
- Periodic cleanup of uploaded files
- Performance monitoring for large documents

## Support

For issues or questions:
1. Check the logs in `backend/logs/`
2. Verify API keys are correctly configured
3. Ensure all dependencies are installed
4. Check database connectivity

## License

[Add your license information here]