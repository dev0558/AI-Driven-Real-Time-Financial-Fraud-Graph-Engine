"""
Unit tests for the FraudAnalyzer service.

These tests verify that the refactored fraud analysis logic
maintains the same behavior as the original implementation.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch

from app.services.fraud_analyzer import (
    FraudAnalyzer,
    AnalysisContext,
    AnalysisConfig,
    RiskSignal,
)
from app.models.schemas import TransactionIngest, Location, ChannelType, RiskLevel


@pytest.fixture
def analyzer():
    """Create a FraudAnalyzer instance with default config."""
    return FraudAnalyzer()


@pytest.fixture
def custom_config():
    """Create a custom config for testing."""
    return AnalysisConfig(
        velocity_1h_high=5,
        device_critical=8,
        high_risk_countries=["XX", "YY"],
    )


@pytest.fixture
def sample_transaction():
    """Create a sample transaction for testing."""
    return TransactionIngest(
        txn_id="test-txn-001",
        source_account="acc-001",
        dest_account="acc-002",
        amount=5000.0,
        currency="USD",
        timestamp=datetime(2024, 1, 15, 14, 30),
        device_id="device-001",
        ip_address="192.168.1.1",
        location=Location(city="New York", country="US", lat=40.7128, lng=-74.0060),
        channel=ChannelType.WEB,
    )


@pytest.fixture
def sample_context(sample_transaction):
    """Create a sample analysis context."""
    return AnalysisContext(
        transaction=sample_transaction,
        account_history={"total_txns": 50, "max_amount": 10000.0},
        device_accounts=["acc-001"],
        ip_accounts=["acc-001"],
        velocity_1h={"txn_count": 2, "total_amount": 1000, "amounts": [500, 500]},
        velocity_24h={"txn_count": 10, "total_amount": 5000, "amounts": [500] * 10},
        velocity_7d={"txn_count": 50, "total_amount": 25000, "amounts": [500] * 50},
    )


class TestRiskSignal:
    """Tests for the RiskSignal dataclass."""

    def test_risk_signal_creation(self):
        signal = RiskSignal(name="test", score=0.5, weight=0.2)
        assert signal.name == "test"
        assert signal.score == 0.5
        assert signal.weight == 0.2
        assert signal.factor is None

    def test_risk_signal_with_factor(self):
        from app.models.schemas import ContributingFactor

        factor = ContributingFactor(factor="test", weight=0.1, description="Test")
        signal = RiskSignal(name="test", score=0.5, weight=0.2, factor=factor)
        assert signal.factor is not None
        assert signal.factor.factor == "test"


class TestAnalysisConfig:
    """Tests for the AnalysisConfig dataclass."""

    def test_default_config_values(self):
        config = AnalysisConfig()
        assert config.velocity_1h_high == 10
        assert config.device_critical == 10
        assert config.structuring_lower == 9000.0
        assert config.weight_velocity == 0.25

    def test_custom_config_values(self, custom_config):
        assert custom_config.velocity_1h_high == 5
        assert custom_config.device_critical == 8
        assert custom_config.high_risk_countries == ["XX", "YY"]


class TestVelocityAnalysis:
    """Tests for velocity analysis."""

    def test_high_velocity_1h(self, analyzer, sample_context):
        """Test detection of high 1-hour velocity."""
        sample_context.velocity_1h = {"txn_count": 15, "total_amount": 7500, "amounts": []}
        signal = analyzer._analyze_velocity(sample_context)

        assert signal.name == "velocity"
        assert signal.score > 0.5
        assert signal.factor is not None
        assert signal.factor.factor == "velocity_1h"

    def test_elevated_24h_velocity(self, analyzer, sample_context):
        """Test detection of elevated 24-hour velocity."""
        sample_context.velocity_1h = {"txn_count": 6, "total_amount": 3000, "amounts": []}
        sample_context.velocity_24h = {"txn_count": 60, "total_amount": 30000, "amounts": []}
        signal = analyzer._analyze_velocity(sample_context)

        assert signal.factor is not None
        assert signal.factor.factor == "velocity_24h"

    def test_high_weekly_volume(self, analyzer, sample_context):
        """Test detection of high weekly volume."""
        sample_context.velocity_1h = {"txn_count": 3, "total_amount": 1500, "amounts": []}
        sample_context.velocity_24h = {"txn_count": 20, "total_amount": 10000, "amounts": []}
        sample_context.velocity_7d = {"txn_count": 250, "total_amount": 125000, "amounts": []}
        signal = analyzer._analyze_velocity(sample_context)

        assert signal.factor is not None
        assert signal.factor.factor == "velocity_7d"

    def test_normal_velocity(self, analyzer, sample_context):
        """Test normal velocity produces low score."""
        sample_context.velocity_1h = {"txn_count": 1, "total_amount": 500, "amounts": []}
        sample_context.velocity_24h = {"txn_count": 5, "total_amount": 2500, "amounts": []}
        sample_context.velocity_7d = {"txn_count": 20, "total_amount": 10000, "amounts": []}
        signal = analyzer._analyze_velocity(sample_context)

        assert signal.score <= 0.1
        assert signal.factor is None


class TestDeviceSharingAnalysis:
    """Tests for device sharing analysis."""

    def test_critical_device_sharing(self, analyzer, sample_context):
        """Test detection of critical device sharing (10+ accounts)."""
        sample_context.device_accounts = [f"acc-{i}" for i in range(12)]
        signal = analyzer._analyze_device_sharing(sample_context)

        assert signal.score == 1.0
        assert signal.factor.factor == "device_sharing_critical"

    def test_high_device_sharing(self, analyzer, sample_context):
        """Test detection of high device sharing (5-9 accounts)."""
        sample_context.device_accounts = [f"acc-{i}" for i in range(7)]
        signal = analyzer._analyze_device_sharing(sample_context)

        assert signal.score == 0.8
        assert signal.factor.factor == "device_sharing_high"

    def test_medium_device_sharing(self, analyzer, sample_context):
        """Test detection of medium device sharing (3-4 accounts)."""
        sample_context.device_accounts = ["acc-1", "acc-2", "acc-3", "acc-4"]
        signal = analyzer._analyze_device_sharing(sample_context)

        assert signal.score == 0.5
        assert signal.factor.factor == "device_sharing_medium"

    def test_no_device_sharing(self, analyzer, sample_context):
        """Test single account using device."""
        sample_context.device_accounts = ["acc-001"]
        signal = analyzer._analyze_device_sharing(sample_context)

        assert signal.score == 0.0
        assert signal.factor is None


class TestIPRiskAnalysis:
    """Tests for IP risk analysis."""

    def test_critical_ip_sharing(self, analyzer, sample_context):
        """Test detection of critical IP sharing."""
        sample_context.ip_accounts = [f"acc-{i}" for i in range(25)]
        signal = analyzer._analyze_ip_risk(sample_context)

        assert signal.score == 0.9
        assert signal.factor.factor == "ip_sharing_critical"

    def test_high_risk_country(self, analyzer, sample_context):
        """Test detection of high-risk country."""
        sample_context.transaction.location = Location(
            city="Unknown", country="IR", lat=0, lng=0
        )
        signal = analyzer._analyze_ip_risk(sample_context)

        assert signal.score == 0.7
        assert signal.factor.factor == "high_risk_country"

    def test_country_risk_overrides_low_ip_sharing(self, analyzer, sample_context):
        """Test that country risk takes precedence over low IP sharing."""
        sample_context.ip_accounts = ["acc-1", "acc-2"]  # Low IP sharing
        sample_context.transaction.location = Location(
            city="Unknown", country="NK", lat=0, lng=0
        )
        signal = analyzer._analyze_ip_risk(sample_context)

        assert signal.score == 0.7
        assert signal.factor.factor == "high_risk_country"


class TestAmountPatternAnalysis:
    """Tests for amount pattern analysis."""

    def test_structuring_pattern(self, analyzer, sample_context):
        """Test detection of structuring pattern (multiple near-$10K transactions)."""
        sample_context.transaction.amount = 9500.0
        sample_context.velocity_24h = {
            "txn_count": 4,
            "total_amount": 38000,
            "amounts": [9500, 9600, 9400, 9500],
        }
        signal = analyzer._analyze_amount_patterns(sample_context)

        assert signal.score == 0.95
        assert signal.factor.factor == "structuring_pattern"

    def test_suspected_structuring(self, analyzer, sample_context):
        """Test detection of suspected structuring (2 near-$10K transactions)."""
        sample_context.transaction.amount = 9500.0
        sample_context.velocity_24h = {
            "txn_count": 3,
            "total_amount": 14500,
            "amounts": [9500, 5000],
        }
        signal = analyzer._analyze_amount_patterns(sample_context)

        assert signal.score == 0.7
        assert signal.factor.factor == "structuring_suspected"

    def test_unusual_large_amount(self, analyzer, sample_context):
        """Test detection of unusually large transaction."""
        sample_context.transaction.amount = 75000.0
        sample_context.account_history = {"max_amount": 30000.0, "total_txns": 100}
        signal = analyzer._analyze_amount_patterns(sample_context)

        assert signal.score == 0.6
        assert signal.factor.factor == "unusual_large_amount"

    def test_micro_transaction(self, analyzer, sample_context):
        """Test detection of micro-transaction."""
        sample_context.transaction.amount = 0.50
        signal = analyzer._analyze_amount_patterns(sample_context)

        assert signal.score == 0.3
        assert signal.factor.factor == "micro_transaction"

    def test_normal_amount(self, analyzer, sample_context):
        """Test normal amount produces no risk signal."""
        sample_context.transaction.amount = 500.0
        signal = analyzer._analyze_amount_patterns(sample_context)

        assert signal.score == 0.0
        assert signal.factor is None


class TestTimingAnalysis:
    """Tests for timing analysis."""

    def test_late_night_established_account(self, analyzer, sample_context):
        """Test late-night transaction for established account."""
        sample_context.transaction.timestamp = datetime(2024, 1, 15, 3, 0)
        sample_context.account_history = {"total_txns": 50}
        signal = analyzer._analyze_timing(sample_context)

        assert signal.score == 0.5
        assert signal.factor.factor == "unusual_hour"

    def test_late_night_new_account(self, analyzer, sample_context):
        """Test late-night transaction for new account."""
        sample_context.transaction.timestamp = datetime(2024, 1, 15, 2, 0)
        sample_context.account_history = {"total_txns": 5}
        signal = analyzer._analyze_timing(sample_context)

        assert signal.score == 0.3
        assert signal.factor.factor == "late_night_transaction"

    def test_normal_hours(self, analyzer, sample_context):
        """Test transaction during normal hours."""
        sample_context.transaction.timestamp = datetime(2024, 1, 15, 14, 0)
        signal = analyzer._analyze_timing(sample_context)

        assert signal.score == 0.0
        assert signal.factor is None


class TestScoreAggregation:
    """Tests for score aggregation."""

    def test_aggregate_low_risk_signals(self, analyzer):
        """Test aggregation of low-risk signals."""
        signals = [
            RiskSignal(name="velocity", score=0.1, weight=0.25),
            RiskSignal(name="device", score=0.0, weight=0.30),
            RiskSignal(name="ip", score=0.1, weight=0.20),
            RiskSignal(name="amount", score=0.0, weight=0.20),
            RiskSignal(name="time", score=0.0, weight=0.05),
        ]
        score = analyzer._aggregate_signals(signals)
        assert score < 0.3

    def test_aggregate_high_risk_signals(self, analyzer):
        """Test aggregation of high-risk signals with non-linear scaling."""
        signals = [
            RiskSignal(name="velocity", score=0.9, weight=0.25),
            RiskSignal(name="device", score=1.0, weight=0.30),
            RiskSignal(name="ip", score=0.7, weight=0.20),
            RiskSignal(name="amount", score=0.8, weight=0.20),
            RiskSignal(name="time", score=0.5, weight=0.05),
        ]
        score = analyzer._aggregate_signals(signals)
        assert score > 0.85

    def test_score_capped_at_one(self, analyzer):
        """Test that score is capped at 1.0."""
        signals = [
            RiskSignal(name="velocity", score=1.0, weight=0.25),
            RiskSignal(name="device", score=1.0, weight=0.30),
            RiskSignal(name="ip", score=1.0, weight=0.20),
            RiskSignal(name="amount", score=1.0, weight=0.20),
            RiskSignal(name="time", score=1.0, weight=0.05),
        ]
        score = analyzer._aggregate_signals(signals)
        assert score == 1.0


class TestRiskLevelDetermination:
    """Tests for risk level determination."""

    def test_high_risk_level(self, analyzer):
        assert analyzer._determine_risk_level(0.90) == RiskLevel.HIGH
        assert analyzer._determine_risk_level(0.85) == RiskLevel.HIGH

    def test_medium_risk_level(self, analyzer):
        assert analyzer._determine_risk_level(0.70) == RiskLevel.MEDIUM
        assert analyzer._determine_risk_level(0.50) == RiskLevel.MEDIUM

    def test_low_risk_level(self, analyzer):
        assert analyzer._determine_risk_level(0.40) == RiskLevel.LOW
        assert analyzer._determine_risk_level(0.10) == RiskLevel.LOW


class TestCustomConfiguration:
    """Tests for custom configuration."""

    def test_custom_thresholds(self, custom_config):
        """Test that custom thresholds are respected."""
        analyzer = FraudAnalyzer(config=custom_config)

        # With custom velocity_1h_high=5, 6 txns should trigger high velocity
        context = AnalysisContext(
            transaction=TransactionIngest(
                txn_id="test",
                source_account="acc",
                amount=100,
                currency="USD",
                timestamp=datetime.now(),
                device_id="dev",
                ip_address="1.1.1.1",
                location=Location(city="Test", country="US", lat=0, lng=0),
                channel=ChannelType.WEB,
            ),
            account_history={},
            device_accounts=["acc"],
            ip_accounts=["acc"],
            velocity_1h={"txn_count": 6, "total_amount": 600, "amounts": []},
            velocity_24h={"txn_count": 10, "total_amount": 1000, "amounts": []},
            velocity_7d={"txn_count": 20, "total_amount": 2000, "amounts": []},
        )

        signal = analyzer._analyze_velocity(context)
        assert signal.factor is not None
        assert signal.factor.factor == "velocity_1h"

    def test_custom_high_risk_countries(self, custom_config):
        """Test custom high-risk country list."""
        analyzer = FraudAnalyzer(config=custom_config)
        score, factor = analyzer._evaluate_country_risk("XX")

        assert score == 0.7
        assert factor is not None

        # Original high-risk country should not trigger
        score, factor = analyzer._evaluate_country_risk("IR")
        assert score == 0.0
        assert factor is None


class TestComputeFraudScore:
    """Integration tests for the main scoring function."""

    def test_compute_fraud_score_returns_factors(self, analyzer, sample_context):
        """Test that _compute_fraud_score returns proper structure."""
        score, factors = analyzer._compute_fraud_score(sample_context)

        assert isinstance(score, float)
        assert 0.0 <= score <= 1.0
        assert isinstance(factors, list)

    def test_factors_sorted_by_weight(self, analyzer, sample_context):
        """Test that factors are sorted by weight descending."""
        # Set up context to produce multiple factors
        sample_context.device_accounts = [f"acc-{i}" for i in range(12)]
        sample_context.velocity_1h = {"txn_count": 15, "total_amount": 7500, "amounts": []}

        score, factors = analyzer._compute_fraud_score(sample_context)

        if len(factors) > 1:
            weights = [f.weight for f in factors]
            assert weights == sorted(weights, reverse=True)
