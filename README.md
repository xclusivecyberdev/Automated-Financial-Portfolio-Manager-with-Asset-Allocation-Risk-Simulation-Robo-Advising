# Automated Financial Portfolio Management System (Robo-Advisor)

A comprehensive robo-advisor platform combining Modern Portfolio Theory, Black-Litterman models, risk-parity allocation, and advanced analytics for automated portfolio management across multiple asset classes.

## Features

### Core Capabilities
- **Multi-Asset Support**: Stocks, Bonds, Crypto, ETFs, Forex, Commodities
- **Risk Assessment**: Intelligent questionnaires for user risk profiling
- **Portfolio Construction**: MPT, Black-Litterman, Risk-Parity, Factor-Based strategies
- **Real-Time Data**: Integration with market data APIs
- **Dynamic Optimization**: Volatility-adjusted, correlation-aware asset allocation
- **Smart Rebalancing**: Periodic, threshold-based, drift-based, tax-loss harvesting
- **Monte Carlo Simulations**: Multi-scenario portfolio performance forecasting
- **Advanced Analytics**: Sharpe Ratio, Beta, VaR, drawdowns, sector exposure

### Dashboard & Visualization
- Performance charts with time-series analysis
- Asset allocation breakdowns
- Sector and geographic exposure
- Risk metrics and correlation matrices
- Drawdown analysis
- Diversification diagrams

### Scenario Analysis
- Crisis simulations
- Inflationary period modeling
- Sector crash scenarios
- Currency shock analysis
- Custom scenario builder

### Planning Tools
- Retirement planning calculators
- Financial goal tracking
- Savings projections
- Investment recommendations

### Security & Compliance
- End-to-end encryption
- Comprehensive audit logs
- Role-Based Access Control (RBAC)
- Secure credential management

## Technology Stack

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL with asyncpg
- **Authentication**: JWT with bcrypt
- **Task Queue**: Celery with Redis
- **APIs**: Alpha Vantage, Yahoo Finance, CoinGecko

### Frontend
- **Framework**: React 18 + TypeScript
- **State Management**: Redux Toolkit
- **Charts**: Recharts, D3.js, Plotly
- **UI Components**: Material-UI
- **Forms**: React Hook Form

### Analytics & ML
- **Optimization**: SciPy, CVXPY
- **Numerical Computing**: NumPy, Pandas
- **Statistics**: Statsmodels, scikit-learn
- **Backtesting**: Backtrader, PyPortfolioOpt
- **Notebooks**: Jupyter Lab

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Monitoring**: Prometheus + Grafana
- **Logging**: ELK Stack
- **CI/CD**: GitHub Actions

## Project Structure

```
.
├── backend/                    # FastAPI backend application
│   ├── app/
│   │   ├── api/               # API routes
│   │   ├── core/              # Core configurations
│   │   ├── models/            # Database models
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── services/          # Business logic
│   │   ├── engines/           # Portfolio construction engines
│   │   ├── optimization/      # Portfolio optimization
│   │   ├── analytics/         # Risk metrics & analytics
│   │   ├── integrations/      # Market data APIs
│   │   └── utils/             # Utility functions
│   ├── tests/                 # Backend tests
│   └── requirements.txt       # Python dependencies
├── frontend/                   # React frontend
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── pages/             # Page components
│   │   ├── hooks/             # Custom hooks
│   │   ├── services/          # API services
│   │   ├── store/             # Redux store
│   │   ├── types/             # TypeScript types
│   │   └── utils/             # Utility functions
│   ├── public/                # Static assets
│   └── package.json           # NPM dependencies
├── notebooks/                  # Jupyter notebooks
│   ├── model_training/        # ML model training
│   ├── backtesting/           # Strategy backtesting
│   └── analysis/              # Data analysis
├── docs/                       # Documentation
│   ├── api/                   # API documentation
│   ├── models/                # Mathematical models
│   └── deployment/            # Deployment guides
├── scripts/                    # Utility scripts
├── docker/                     # Docker configurations
├── .github/                    # GitHub Actions workflows
└── docker-compose.yml         # Docker Compose configuration
```

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Redis 7+
- Docker & Docker Compose (optional)

### Installation

#### 1. Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Initialize database
alembic upgrade head

# Run development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 2. Frontend Setup
```bash
cd frontend
npm install

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Run development server
npm start
```

#### 3. Docker Setup (Alternative)
```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### API Documentation
Once the backend is running, access:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Frontend Application
Access the dashboard at: http://localhost:3000

## Configuration

### Backend Configuration (.env)
```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/robo_advisor

# Security
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# API Keys
ALPHA_VANTAGE_API_KEY=your-key
POLYGON_API_KEY=your-key
COINGECKO_API_KEY=your-key

# Redis
REDIS_URL=redis://localhost:6379

# Environment
ENVIRONMENT=development
```

### Frontend Configuration (.env)
```env
REACT_APP_API_URL=http://localhost:8000
REACT_APP_WS_URL=ws://localhost:8000/ws
```

## Portfolio Construction Models

### 1. Modern Portfolio Theory (MPT)
Markowitz mean-variance optimization for efficient frontier construction.

**Mathematical Foundation**:
- Minimize: σ²ₚ = wᵀΣw
- Subject to: wᵀμ = μₚ, wᵀ1 = 1, w ≥ 0

### 2. Black-Litterman Model
Combines market equilibrium with investor views for robust allocation.

**Steps**:
1. Calculate implied equilibrium returns: Π = λΣwₘₖₜ
2. Incorporate views: E[R] = [(τΣ)⁻¹ + PᵀΩ⁻¹P]⁻¹[(τΣ)⁻¹Π + PᵀΩ⁻¹Q]
3. Optimize portfolio with adjusted returns

### 3. Risk-Parity Allocation
Equal risk contribution from each asset.

**Objective**: RC_i = w_i × (Σw)_i / σₚ = 1/N for all i

### 4. Factor-Based Strategies
Multi-factor models (value, momentum, quality, size, low volatility).

**Model**: R_i = α + β₁F₁ + β₂F₂ + ... + βₙFₙ + ε

## Risk Metrics

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **Sharpe Ratio** | (Rₚ - Rբ) / σₚ | Risk-adjusted return |
| **Beta** | Cov(Rₚ, Rₘ) / Var(Rₘ) | Market sensitivity |
| **VaR (95%)** | -Percentile₅(returns) | Maximum loss at 95% confidence |
| **Max Drawdown** | min(Peak - Trough) / Peak | Largest peak-to-trough decline |
| **Sortino Ratio** | (Rₚ - Rբ) / σ_downside | Downside risk-adjusted return |

## API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `POST /api/auth/refresh` - Refresh token

### Risk Assessment
- `GET /api/risk/questionnaire` - Get risk questionnaire
- `POST /api/risk/submit` - Submit risk assessment
- `GET /api/risk/profile` - Get user risk profile

### Portfolio Management
- `GET /api/portfolios` - List user portfolios
- `POST /api/portfolios` - Create portfolio
- `GET /api/portfolios/{id}` - Get portfolio details
- `PUT /api/portfolios/{id}` - Update portfolio
- `DELETE /api/portfolios/{id}` - Delete portfolio

### Portfolio Optimization
- `POST /api/optimize/mpt` - MPT optimization
- `POST /api/optimize/black-litterman` - Black-Litterman optimization
- `POST /api/optimize/risk-parity` - Risk-parity optimization
- `POST /api/optimize/factor-based` - Factor-based optimization

### Analytics
- `GET /api/analytics/performance` - Portfolio performance
- `GET /api/analytics/risk-metrics` - Risk metrics calculation
- `GET /api/analytics/correlation` - Asset correlation matrix
- `POST /api/analytics/monte-carlo` - Monte Carlo simulation

### Market Data
- `GET /api/market/quote/{symbol}` - Real-time quote
- `GET /api/market/historical/{symbol}` - Historical data
- `GET /api/market/search` - Symbol search

### Rebalancing
- `POST /api/rebalance/periodic` - Periodic rebalancing
- `POST /api/rebalance/threshold` - Threshold-based rebalancing
- `POST /api/rebalance/drift` - Drift-based rebalancing
- `POST /api/rebalance/tax-loss-harvest` - Tax-loss harvesting

## Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v --cov=app
```

### Frontend Tests
```bash
cd frontend
npm test
npm run test:coverage
```

## Deployment

### Production Build
```bash
# Backend
docker build -t robo-advisor-backend -f docker/Dockerfile.backend .

# Frontend
docker build -t robo-advisor-frontend -f docker/Dockerfile.frontend .

# Deploy with docker-compose
docker-compose -f docker-compose.prod.yml up -d
```

### Environment Variables (Production)
Ensure all sensitive credentials are properly secured using secret management tools like AWS Secrets Manager or HashiCorp Vault.

## Security Considerations

1. **Data Encryption**: All sensitive data encrypted at rest (AES-256) and in transit (TLS 1.3)
2. **Authentication**: JWT tokens with short expiration and refresh token rotation
3. **Authorization**: Role-based access control with granular permissions
4. **Audit Logging**: Comprehensive audit trails for all financial operations
5. **Rate Limiting**: API rate limiting to prevent abuse
6. **Input Validation**: Strict input validation and sanitization
7. **SQL Injection Prevention**: Parameterized queries via SQLAlchemy ORM

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This software is for educational and research purposes. It does not constitute financial advice. Users should consult with qualified financial advisors before making investment decisions. Past performance does not guarantee future results.

## Support

For issues and questions:
- Open an issue on GitHub
- Check the documentation in the `docs/` directory
- Review the API documentation at `/docs`

## Roadmap

- [ ] Machine learning-based return predictions
- [ ] ESG (Environmental, Social, Governance) scoring
- [ ] Options and derivatives support
- [ ] Multi-currency support
- [ ] Real broker API integration (Alpaca, Interactive Brokers)
- [ ] Mobile application (React Native)
- [ ] Advanced tax optimization strategies
- [ ] Robo-advisor chatbot with NLP
- [ ] Social trading features
- [ ] Institutional portfolio management tools

---

Built with ❤️ for smart investing
