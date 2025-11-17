# Robo-Advisor Platform API Guide

Complete guide for using the Automated Financial Portfolio Management System API.

## Table of Contents

1. [Authentication](#authentication)
2. [Portfolio Optimization](#portfolio-optimization)
3. [Market Data](#market-data)
4. [Analytics & Risk Metrics](#analytics--risk-metrics)
5. [Portfolio Management](#portfolio-management)
6. [Rebalancing](#rebalancing)
7. [Risk Assessment](#risk-assessment)

---

## Base URL

```
Development: http://localhost:8000/api/v1
Production: https://your-domain.com/api/v1
```

## Authentication

### Register New User

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "johndoe",
    "password": "SecurePass123!",
    "full_name": "John Doe"
  }'
```

### Login

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=johndoe&password=SecurePass123!"
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer"
}
```

### Use Token

Include the access token in all subsequent requests:

```bash
curl -X GET "http://localhost:8000/api/v1/portfolios" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

---

## Portfolio Optimization

### 1. Modern Portfolio Theory (MPT)

Maximize Sharpe ratio or minimize variance.

```bash
curl -X POST "http://localhost:8000/api/v1/optimize/mpt" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "symbols": ["AAPL", "GOOGL", "MSFT", "AMZN", "JPM"],
    "period": "1y",
    "optimization_type": "max_sharpe",
    "risk_free_rate": 0.02,
    "max_weight": 0.40,
    "min_weight": 0.0
  }'
```

Response:
```json
{
  "method": "MPT",
  "weights": {
    "AAPL": 0.25,
    "GOOGL": 0.20,
    "MSFT": 0.30,
    "AMZN": 0.15,
    "JPM": 0.10
  },
  "expected_return": 0.15,
  "volatility": 0.18,
  "sharpe_ratio": 0.72,
  "success": true
}
```

### 2. Black-Litterman Model

Combine market equilibrium with investor views.

```bash
curl -X POST "http://localhost:8000/api/v1/optimize/black-litterman" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "symbols": ["AAPL", "GOOGL", "MSFT", "AMZN"],
    "period": "1y",
    "views": [
      {
        "type": "absolute",
        "asset": "AAPL",
        "view": 0.20,
        "confidence": 0.8
      },
      {
        "type": "relative",
        "asset": ["GOOGL", "MSFT"],
        "view": 0.05,
        "confidence": 0.6
      }
    ],
    "risk_aversion": 2.5,
    "tau": 0.025
  }'
```

### 3. Risk Parity

Equal risk contribution from each asset.

```bash
curl -X POST "http://localhost:8000/api/v1/optimize/risk-parity" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "symbols": ["SPY", "AGG", "GLD", "VNQ"],
    "period": "2y",
    "hierarchical": false,
    "include_returns": true
  }'
```

### 4. Factor-Based Strategy

Multi-factor optimization (value, momentum, quality, size, low volatility).

```bash
curl -X POST "http://localhost:8000/api/v1/optimize/factor-based" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "symbols": ["AAPL", "GOOGL", "MSFT", "AMZN", "JPM"],
    "period": "1y",
    "factor_weights": {
      "value": 0.20,
      "momentum": 0.30,
      "quality": 0.20,
      "size": 0.15,
      "low_volatility": 0.15
    }
  }'
```

### 5. Compare All Strategies

```bash
curl -X POST "http://localhost:8000/api/v1/optimize/compare" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "symbols": ["AAPL", "GOOGL", "MSFT", "AMZN", "JPM"],
    "period": "1y"
  }'
```

---

## Market Data

### Get Real-Time Quote

```bash
# Stock quote
curl -X GET "http://localhost:8000/api/v1/market/quote/AAPL" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Crypto quote
curl -X GET "http://localhost:8000/api/v1/market/quote/bitcoin?asset_class=crypto" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Historical Data

```bash
curl -X GET "http://localhost:8000/api/v1/market/historical/AAPL?period=1y&interval=1d" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Search Symbols

```bash
curl -X GET "http://localhost:8000/api/v1/market/search?query=apple&limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Fundamentals

```bash
curl -X GET "http://localhost:8000/api/v1/market/fundamentals/AAPL" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Market Indices

```bash
curl -X GET "http://localhost:8000/api/v1/market/indices" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Analytics & Risk Metrics

### Monte Carlo Simulation

Forecast portfolio performance over time.

```bash
curl -X POST "http://localhost:8000/api/v1/analytics/monte-carlo" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "initial_value": 100000,
    "expected_return": 0.08,
    "volatility": 0.15,
    "num_years": 30,
    "num_simulations": 10000,
    "monthly_contribution": 500,
    "contribution_growth_rate": 0.03,
    "target_value": 1000000
  }'
```

Response includes:
- Statistics (mean, median, min, max)
- Percentile paths (5th, 25th, 50th, 75th, 95th)
- Probability of reaching target
- Distribution of final values

### Calculate Risk Metrics

Comprehensive risk analysis (Sharpe, Beta, VaR, drawdowns).

```bash
curl -X POST "http://localhost:8000/api/v1/analytics/risk-metrics" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "symbols": ["AAPL", "GOOGL", "MSFT"],
    "weights": {
      "AAPL": 0.40,
      "GOOGL": 0.30,
      "MSFT": 0.30
    },
    "period": "1y",
    "benchmark_symbol": "^GSPC"
  }'
```

Response includes:
- Total return
- Annualized return
- Volatility
- Sharpe ratio
- Sortino ratio
- Beta
- Alpha
- VaR (95%, 99%)
- CVaR
- Maximum drawdown
- Calmar ratio

### Get Correlation Matrix

```bash
curl -X GET "http://localhost:8000/api/v1/analytics/correlation/AAPL,GOOGL,MSFT,AMZN?period=1y" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Portfolio Management

### Create Portfolio

```bash
curl -X POST "http://localhost:8000/api/v1/portfolios" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "name": "Retirement Portfolio",
    "description": "Long-term retirement savings",
    "strategy": "mpt",
    "initial_value": 100000,
    "target_allocation": {
      "stocks": 0.60,
      "bonds": 0.30,
      "alternatives": 0.10
    }
  }'
```

### List Portfolios

```bash
curl -X GET "http://localhost:8000/api/v1/portfolios" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Portfolio Details

```bash
curl -X GET "http://localhost:8000/api/v1/portfolios/1" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Rebalancing

### Calculate Rebalancing Trades

```bash
curl -X POST "http://localhost:8000/api/v1/rebalance/calculate-trades" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "current_holdings": {
      "AAPL": 100,
      "GOOGL": 50,
      "MSFT": 75
    },
    "current_prices": {
      "AAPL": 150.00,
      "GOOGL": 120.00,
      "MSFT": 280.00
    },
    "target_weights": {
      "AAPL": 0.33,
      "GOOGL": 0.33,
      "MSFT": 0.34
    },
    "cash_available": 5000
  }'
```

### Check If Rebalancing Needed

```bash
curl -X POST "http://localhost:8000/api/v1/rebalance/check-threshold" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "current_weights": {
      "AAPL": 0.40,
      "GOOGL": 0.35,
      "MSFT": 0.25
    },
    "target_weights": {
      "AAPL": 0.33,
      "GOOGL": 0.33,
      "MSFT": 0.34
    },
    "threshold": 0.05
  }'
```

### Smart Rebalancing with Tax Optimization

```bash
curl -X POST "http://localhost:8000/api/v1/rebalance/smart-rebalance" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "current_holdings": {"AAPL": 100, "GOOGL": 50},
    "current_prices": {"AAPL": 150.00, "GOOGL": 120.00},
    "target_weights": {"AAPL": 0.50, "GOOGL": 0.50},
    "cash_available": 0,
    "cost_basis": {"AAPL": 100.00, "GOOGL": 150.00}
  }'
```

### Get Rebalancing Strategy Recommendation

```bash
curl -X GET "http://localhost:8000/api/v1/rebalance/recommend-strategy?portfolio_value=100000&risk_profile=balanced&time_horizon_years=20" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Risk Assessment

### Get Risk Questionnaire

```bash
curl -X GET "http://localhost:8000/api/v1/risk/questionnaire" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Submit Risk Assessment

```bash
curl -X POST "http://localhost:8000/api/v1/risk/submit" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "responses": {
      "q1": {"value": "long", "score": 5},
      "q2": {"value": "buy_more", "score": 5},
      "q3": {"value": "low", "score": 5},
      "q4": {"value": "growth", "score": 4},
      "q5": {"value": "extensive", "score": 4}
    }
  }'
```

Response:
```json
{
  "risk_score": 23,
  "risk_profile": "aggressive",
  "recommended_allocation": {
    "stocks": 0.70,
    "bonds": 0.15,
    "cash": 0.05,
    "alternatives": 0.10
  },
  "description": "Focus on maximum growth with higher volatility tolerance"
}
```

---

## Python Example

```python
import requests

# Configuration
BASE_URL = "http://localhost:8000/api/v1"
USERNAME = "demo"
PASSWORD = "demo"

# Login
response = requests.post(
    f"{BASE_URL}/auth/login",
    data={"username": USERNAME, "password": PASSWORD}
)
token = response.json()["access_token"]

# Headers for authenticated requests
headers = {"Authorization": f"Bearer {token}"}

# Optimize portfolio using MPT
optimization_request = {
    "symbols": ["AAPL", "GOOGL", "MSFT", "AMZN", "JPM"],
    "period": "1y",
    "optimization_type": "max_sharpe",
    "risk_free_rate": 0.02,
    "max_weight": 0.40
}

response = requests.post(
    f"{BASE_URL}/optimize/mpt",
    json=optimization_request,
    headers=headers
)

result = response.json()
print(f"Optimal Weights: {result['weights']}")
print(f"Sharpe Ratio: {result['sharpe_ratio']:.4f}")

# Run Monte Carlo simulation
mc_request = {
    "initial_value": 100000,
    "expected_return": 0.08,
    "volatility": 0.15,
    "num_years": 30,
    "num_simulations": 10000,
    "monthly_contribution": 500
}

response = requests.post(
    f"{BASE_URL}/analytics/monte-carlo",
    json=mc_request,
    headers=headers
)

mc_result = response.json()
print(f"Median Final Value: ${mc_result['statistics']['median_final_value']:,.0f}")
```

---

## Error Handling

All endpoints return standard HTTP status codes:

- **200 OK**: Request successful
- **201 Created**: Resource created successfully
- **400 Bad Request**: Invalid request parameters
- **401 Unauthorized**: Authentication required
- **403 Forbidden**: Insufficient permissions
- **404 Not Found**: Resource not found
- **422 Unprocessable Entity**: Validation error
- **500 Internal Server Error**: Server error

Error Response Format:
```json
{
  "detail": "Error message describing what went wrong",
  "message": "User-friendly error message"
}
```

---

## Rate Limiting

Default rate limits:
- 100 requests per minute per user
- 1000 requests per hour per user

Rate limit headers:
- `X-RateLimit-Limit`: Maximum requests allowed
- `X-RateLimit-Remaining`: Requests remaining
- `X-RateLimit-Reset`: Time when limit resets

---

## Interactive API Documentation

Access the interactive Swagger UI documentation:

```
http://localhost:8000/api/v1/docs
```

Access the ReDoc documentation:

```
http://localhost:8000/api/v1/redoc
```

---

## WebSocket Support (Coming Soon)

Real-time portfolio updates and market data streams will be available via WebSocket:

```
ws://localhost:8000/ws/portfolio/{portfolio_id}
```

---

## Support

For issues, questions, or feature requests:
- GitHub Issues: https://github.com/your-repo/issues
- API Documentation: http://localhost:8000/api/v1/docs
- Email: support@roboadvisor.com
