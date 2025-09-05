# ITPS - Intelligent Trip Planning System

A comprehensive aviation business management platform with AI-powered automation and modern dashboard interface.

## 🚀 Features

### Core Aviation Management
- **Trip Planning & Management** - Complete trip lifecycle management
- **Vendor Orchestration** - Automated vendor quote requests and management
- **Permit Management** - International flight permits and documentation
- **Real-time Dashboard** - Modern Next.js frontend with live data

### AI/ML Capabilities
- **Email Classification** - Automatic categorization of incoming emails
- **Smart Trip Creation** - Auto-generate trips from email requests
- **Pricing Prediction** - ML-powered vendor quote predictions
- **Demand Forecasting** - 7-day booking demand predictions
- **Cost Optimization** - AI-driven savings recommendations

### Dashboard Features
- **Interactive Charts** - Demand forecasting with Recharts
- **Email Processing** - Categorized email management with search
- **Vendor Quotes** - Comprehensive quote management by service type
- **ML Insights** - Performance metrics and AI analytics
- **Responsive Design** - Works on desktop, tablet, and mobile

## 🛠 Tech Stack

### Backend
- **FastAPI** - Modern Python web framework
- **Docker & Docker Compose** - Containerization
- **Redis** - Caching and session management
- **Python ML Libraries** - pandas, scikit-learn, numpy

### Frontend
- **Next.js 15** - React framework with App Router
- **React 19** - Latest React features
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first styling
- **shadcn/ui** - Modern UI components
- **Recharts** - Interactive data visualization

### Infrastructure
- **Uvicorn** - ASGI server
- **CORS** - Cross-origin resource sharing
- **Docker** - Development and deployment

## 📦 Installation

### Prerequisites
- Docker Desktop
- Node.js 18+ (for frontend development)
- Python 3.11+ (for direct API development)

### Quick Start with Docker

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/itps-project.git
   cd itps-project
   ```

2. **Start the backend services**
   ```bash
   docker-compose up -d
   ```

3. **Install frontend dependencies**
   ```bash
   cd itps-frontend
   npm install --legacy-peer-deps
   ```

4. **Start the frontend**
   ```bash
   npm run dev
   ```

5. **Access the application**
   - Frontend Dashboard: http://localhost:3001/dashboard
   - API Documentation: http://localhost:8000/docs
   - Legacy Admin Panel: http://localhost:8000/admin

### Development Setup

#### Backend (Python)
```bash
# Install dependencies
pip install -r requirements.txt

# Set Python path
export PYTHONPATH=.  # Linux/Mac
$env:PYTHONPATH = "."  # Windows PowerShell

# Run API directly
python app/main.py
```

#### Frontend (Next.js)
```bash
cd itps-frontend
npm install --legacy-peer-deps
npm run dev
```

## 🎯 Usage

### Creating Sample Data
```bash
# Generate comprehensive test data
python create_comprehensive_sample_data.py

# Send test emails for ML processing
python send_fake_emails.py

# Create direct trip requests
python create_direct_trips.py
```

### API Endpoints

#### Core Endpoints
- `GET /health` - System health check
- `GET /api/v1/trips` - List all trips
- `POST /api/v1/trips` - Create new trip
- `GET /admin` - Legacy admin interface

#### ML Endpoints
- `POST /api/v1/email/process` - Process and classify emails
- `GET /api/v1/ml/dashboard` - ML performance metrics
- `GET /api/v1/ml/demand/forecast` - Demand predictions
- `GET /api/v1/ml/pricing/predict` - Price predictions

### Dashboard Navigation

1. **Dashboard** - Overview with charts and key metrics
2. **Active Trips** - Comprehensive trip management table
3. **ML Insights** - AI performance and cost optimization
4. **Demand Forecast** - 7-day booking predictions
5. **Email Processing** - Categorized email management
6. **Vendor Quotes** - Service provider quotes by type

## 🧠 Machine Learning Features

### Email Classification
- Automatic categorization (trip requests, inquiries, support)
- Entity extraction (airports, dates, passenger count)
- Confidence scoring and routing

### Demand Forecasting
- 7-day booking predictions
- Confidence intervals
- Crew recommendations
- Dynamic pricing multipliers

### Pricing Prediction
- Vendor quote estimation
- Historical data analysis
- Cost optimization recommendations

## 🔧 Configuration

### Environment Variables
```bash
# API Configuration
PYTHONPATH=.
ML_ENABLED=true

# Frontend Configuration
NEXT_PUBLIC_ITPS_API_URL=http://localhost:8000
```

### Docker Services
- `itps-api` - FastAPI backend (port 8000)
- `email-processor` - Email processing service
- `redis` - Caching service (port 6379)

## 📊 Sample Data

The system includes comprehensive sample data:
- 50+ sample trips across multiple routes
- Vendor quotes for FBO, fuel, catering, maintenance, permits
- ML training data for email classification
- Demand forecasting historical data

## 🚀 Deployment

### Docker Production
```bash
docker-compose up --build -d
```

### Frontend Build
```bash
cd itps-frontend
npm run build
npm start
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙋‍♂️ Support

For support and questions:
- Create an issue on GitHub
- Check the API documentation at `/docs`
- Review the sample data scripts for examples

## 🛣 Roadmap

- [ ] Real email integration (IMAP/SMTP)
- [ ] Advanced ML model training
- [ ] Mobile app development
- [ ] Integration with aviation APIs
- [ ] Multi-tenant architecture
- [ ] Advanced reporting features

---

**Built with ❤️ for the aviation industry**