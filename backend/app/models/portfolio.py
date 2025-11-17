"""
Portfolio database models
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.core.database import Base


class PortfolioStrategy(str, enum.Enum):
    """Portfolio strategy enumeration"""
    MPT = "mpt"  # Modern Portfolio Theory
    BLACK_LITTERMAN = "black_litterman"
    RISK_PARITY = "risk_parity"
    FACTOR_BASED = "factor_based"
    CUSTOM = "custom"


class RebalanceStrategy(str, enum.Enum):
    """Rebalancing strategy enumeration"""
    PERIODIC = "periodic"
    THRESHOLD_BASED = "threshold_based"
    DRIFT_BASED = "drift_based"
    TAX_LOSS_HARVESTING = "tax_loss_harvesting"


class Portfolio(Base):
    """Portfolio model"""
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)

    # Strategy
    strategy = Column(SQLEnum(PortfolioStrategy), default=PortfolioStrategy.MPT)
    rebalance_strategy = Column(SQLEnum(RebalanceStrategy), default=RebalanceStrategy.PERIODIC)

    # Portfolio value
    initial_value = Column(Float, default=0.0)
    current_value = Column(Float, default=0.0)
    cash_balance = Column(Float, default=0.0)

    # Status
    is_active = Column(Boolean, default=True)
    is_simulated = Column(Boolean, default=True)  # True for paper trading

    # Target allocation constraints
    target_allocation = Column(JSON, nullable=True)  # Asset class targets
    constraints = Column(JSON, nullable=True)  # Investment constraints

    # Performance metrics (cached)
    total_return = Column(Float, default=0.0)
    annualized_return = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, nullable=True)
    sortino_ratio = Column(Float, nullable=True)
    max_drawdown = Column(Float, nullable=True)
    volatility = Column(Float, nullable=True)
    beta = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_rebalanced = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="portfolios")
    holdings = relationship("Holding", back_populates="portfolio", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="portfolio", cascade="all, delete-orphan")
    rebalance_history = relationship("RebalanceHistory", back_populates="portfolio", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Portfolio(id={self.id}, name={self.name}, value=${self.current_value:.2f})>"


class AssetClass(str, enum.Enum):
    """Asset class enumeration"""
    STOCK = "stock"
    BOND = "bond"
    ETF = "etf"
    CRYPTO = "crypto"
    FOREX = "forex"
    COMMODITY = "commodity"
    CASH = "cash"


class Holding(Base):
    """Portfolio holding model"""
    __tablename__ = "holdings"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)

    # Asset information
    symbol = Column(String, nullable=False, index=True)
    asset_class = Column(SQLEnum(AssetClass), nullable=False)
    name = Column(String, nullable=True)

    # Position
    quantity = Column(Float, nullable=False, default=0.0)
    average_cost = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    current_value = Column(Float, nullable=False)

    # Allocation
    target_weight = Column(Float, nullable=True)  # Target percentage
    current_weight = Column(Float, nullable=False)  # Current percentage

    # Performance
    unrealized_gain_loss = Column(Float, default=0.0)
    unrealized_gain_loss_pct = Column(Float, default=0.0)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_price_update = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    portfolio = relationship("Portfolio", back_populates="holdings")

    def __repr__(self):
        return f"<Holding(id={self.id}, symbol={self.symbol}, quantity={self.quantity})>"


class TransactionType(str, enum.Enum):
    """Transaction type enumeration"""
    BUY = "buy"
    SELL = "sell"
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    DIVIDEND = "dividend"
    FEE = "fee"
    REBALANCE = "rebalance"


class Transaction(Base):
    """Transaction model"""
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)

    # Transaction details
    transaction_type = Column(SQLEnum(TransactionType), nullable=False)
    symbol = Column(String, nullable=True, index=True)
    asset_class = Column(SQLEnum(AssetClass), nullable=True)

    # Amounts
    quantity = Column(Float, nullable=True)
    price = Column(Float, nullable=True)
    amount = Column(Float, nullable=False)
    fee = Column(Float, default=0.0)

    # Status
    is_executed = Column(Boolean, default=False)
    execution_id = Column(String, nullable=True)  # External broker ID

    # Metadata
    notes = Column(String, nullable=True)
    metadata = Column(JSON, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    executed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    portfolio = relationship("Portfolio", back_populates="transactions")

    def __repr__(self):
        return f"<Transaction(id={self.id}, type={self.transaction_type}, amount=${self.amount:.2f})>"


class RebalanceHistory(Base):
    """Rebalancing history model"""
    __tablename__ = "rebalance_history"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)

    # Rebalancing details
    strategy_used = Column(SQLEnum(RebalanceStrategy), nullable=False)
    reason = Column(String, nullable=True)

    # Portfolio state before/after
    portfolio_value_before = Column(Float, nullable=False)
    portfolio_value_after = Column(Float, nullable=False)
    allocation_before = Column(JSON, nullable=True)
    allocation_after = Column(JSON, nullable=True)

    # Trades executed
    trades_executed = Column(JSON, nullable=True)
    total_trades = Column(Integer, default=0)
    total_fees = Column(Float, default=0.0)

    # Tax implications
    realized_gains = Column(Float, default=0.0)
    realized_losses = Column(Float, default=0.0)
    tax_implications = Column(Float, default=0.0)

    # Timestamp
    rebalanced_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    portfolio = relationship("Portfolio", back_populates="rebalance_history")

    def __repr__(self):
        return f"<RebalanceHistory(id={self.id}, portfolio_id={self.portfolio_id}, strategy={self.strategy_used})>"
