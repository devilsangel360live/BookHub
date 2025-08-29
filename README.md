# BookHub - Digital Library Management System

A modern, polished web portal for browsing, organizing, and managing digital book libraries.

## Features

- **Library Management**: Scan and organize eBooks in multiple formats (ePub, PDF, MOBI, AZW3)
- **Metadata Extraction**: Automatic extraction of title, author, series, genre, and publication year
- **Cover Display**: Embedded cover extraction with fallback to external APIs
- **Responsive UI**: Beautiful, responsive design optimized for desktop, tablet, and mobile
- **Search & Filter**: Advanced filtering by author, genre, year, and reading status

## Tech Stack

- **Backend**: FastAPI + SQLAlchemy + PostgreSQL
- **Frontend**: React + TypeScript + Tailwind CSS
- **Metadata Processing**: ebook-meta, PyPDF2
- **File Storage**: Server-mounted folder system

## Project Structure

```
bookHub/
├── backend/           # FastAPI backend
├── frontend/          # React frontend
├── docker/            # Docker configuration
├── docs/              # Documentation
└── scripts/           # Utility scripts
```

## Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- PostgreSQL 13+
- Docker (optional)

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## Development Phases

- **Phase 1**: Library Backend + UI Foundation (Current)
- **Phase 2**: Categorization + Reading State
- **Phase 3**: User Uploads + Metadata Editing
- **Phase 4**: Library Sync + Integrations
- **Phase 5**: Authentication & User Management
- **Phase 6**: Mobile Applications

## Contributing

This project follows a phased development approach. Each phase builds upon the previous one to create a complete digital library management system.
