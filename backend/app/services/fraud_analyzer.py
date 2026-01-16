"""
Fraud Analysis Service

This module contains the core fraud detection logic that analyzes transactions
and computes fraud risk scores based on various patterns and heuristics.
"""

from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime
from dataclasses import dataclass, field
import logging

from app.core.neo4j_client import neo4j_client
from app.models.schemas import (
    TransactionIngest,
    FraudScoreResponse,
    ContributingFactor,
    RiskLevel,
)

logger = logging.getLogger(__name__)


@dataclass
class AnalysisContext:
    """Context data gathered for fraud analysis."""
    transaction: TransactionIngest
    account_history: Dict[str, Any]
    device_accounts: List[str]
    ip_accounts: List[str]
    velocity_1h: Dict[str, Any]
    velocity_24h: Dict[str, Any]
    velocity_7d: Dict[str, Any]


@dataclass
class RiskSignal:
    """Represents a single risk signal from analysis."""
    name: str
    score: float
    weight: float
    factor: Optional[ContributingFactor] = None


@dataclass
class AnalysisConfig:
    """Configuration constants for fraud analysis."""
    # Velocity thresholds
    velocity_1h_high: int = 10
    velocity_1h_moderate: int = 5
    velocity_24h_high: int = 50
    velocity_7d_high: int = 200
    velocity_max_normalization: float = 20.0

    # Device sharing thresholds
    device_critical: int = 10
    device_high: int = 5
    device_moderate: int = 3

    # IP sharing thresholds
    ip_critical: int = 20
    ip_high: int = 10
    ip_moderate: int = 5

    # Amount thresholds
    structuring_lower: float = 9000.0
    structuring_upper: float = 9900.0
    large_amount: float = 50000.0
    micro_amount: float = 1.0
    unusual_amount_multiplier: float = 2.0

    # Time thresholds
    suspicious_hours: List[int] = field(default_factory=lambda: [0, 1, 2, 3, 4, 5])
    established_account_txn_count: int = 10

    # Risk weights
    weight_velocity: float = 0.25
    weight_device: float = 0.30
    weight_ip: float = 0.20
    weight_amount: float = 0.20
    weight_time: float = 0.05

    # High-risk countries (ISO codes)
    high_risk_countries: List[str] = field(
        default_factory=lambda: ["NK", "IR", "SY", "CU", "RU"]
    )


class FraudAnalyzer:
    """Core fraud analysis engine that evaluates transactions for suspicious patterns."""

    MODEL_VERSION = "v1.0.0"

    def __init__(self, config: Optional[AnalysisConfig] = None):
        self.config = config or AnalysisConfig()

    async def analyze_transaction(self, txn: TransactionIngest) -> FraudScoreResponse:
        """Main entry point for analyzing a transaction."""
        start_time = datetime.now()
        context = await self._gather_context(txn)
        score, factors = self._compute_fraud_score(context)
        risk_level = self._determine_risk_level(score)
        inference_time = (datetime.now() - start_time).total_seconds() * 1000

        return FraudScoreResponse(
            txn_id=txn.txn_id,
            fraud_probability=round(score, 4),
            risk_level=risk_level,
            contributing_factors=factors,
            model_version=self.MODEL_VERSION,
            inference_time_ms=round(inference_time, 2),
        )

    def _determine_risk_level(self, score: float) -> RiskLevel:
        """Map score to risk level."""
        if score >= 0.85:
            return RiskLevel.HIGH
        elif score >= 0.5:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    async def _gather_context(self, txn: TransactionIngest) -> AnalysisContext:
        """Gather all relevant context for analysis."""
        history_query = """
        MATCH (a:Account {account_id: $account_id})-[:INITIATED]->(t:Transaction)
        RETURN count(t) as total_txns,
               sum(t.amount) as total_amount,
               avg(t.amount) as avg_amount,
               max(t.amount) as max_amount,
               collect(t.amount)[-10..] as recent_amounts
        """
        history_result = await neo4j_client.execute_query(
            history_query, {"account_id": txn.source_account}
        )

        device_query = """
        MATCH (a:Account)-[:LOGGED_FROM]->(d:Device {device_id: $device_id})
        RETURN collect(DISTINCT a.account_id) as accounts
        """
        device_result = await neo4j_client.execute_query(
            device_query, {"device_id": txn.device_id}
        )

        ip_query = """
        MATCH (a:Account)-[:CONNECTED_FROM]->(i:IP {address: $ip_address})
        RETURN collect(DISTINCT a.account_id) as accounts
        """
        ip_result = await neo4j_client.execute_query(
            ip_query, {"ip_address": txn.ip_address}
        )

        velocity_1h = await self._get_velocity(txn.source_account, 1)
        velocity_24h = await self._get_velocity(txn.source_account, 24)
        velocity_7d = await self._get_velocity(txn.source_account, 168)

        return AnalysisContext(
            transaction=txn,
            account_history=history_result[0] if history_result else {},
            device_accounts=device_result[0]["accounts"] if device_result else [],
            ip_accounts=ip_result[0]["accounts"] if ip_result else [],
            velocity_1h=velocity_1h,
            velocity_24h=velocity_24h,
            velocity_7d=velocity_7d,
        )

    async def _get_velocity(self, account_id: str, hours: int) -> Dict[str, Any]:
        """Get transaction velocity for a time window."""
        query = """
        MATCH (a:Account {account_id: $account_id})-[:INITIATED]->(t:Transaction)
        WHERE t.timestamp > datetime() - duration({hours: $hours})
        RETURN count(t) as txn_count,
               sum(t.amount) as total_amount,
               collect(t.amount) as amounts
        """
        result = await neo4j_client.execute_query(
            query, {"account_id": account_id, "hours": hours}
        )
        return result[0] if result else {"txn_count": 0, "total_amount": 0, "amounts": []}

    # =========================================================================
    # REFACTORED: Clean, single-responsibility analysis methods
    # =========================================================================

    def _compute_fraud_score(
        self, ctx: AnalysisContext
    ) -> Tuple[float, List[ContributingFactor]]:
        """Compute fraud score by aggregating individual risk signals."""
        signals = [
            self._analyze_velocity(ctx),
            self._analyze_device_sharing(ctx),
            self._analyze_ip_risk(ctx),
            self._analyze_amount_patterns(ctx),
            self._analyze_timing(ctx),
        ]

        factors = [s.factor for s in signals if s.factor is not None]
        final_score = self._aggregate_signals(signals)
        factors.sort(key=lambda f: f.weight, reverse=True)

        return final_score, factors

    def _aggregate_signals(self, signals: List[RiskSignal]) -> float:
        """Aggregate risk signals into a final score with non-linear scaling."""
        total_weight = sum(s.weight for s in signals)
        weighted_sum = sum(s.score * s.weight for s in signals)
        raw_score = weighted_sum / total_weight if total_weight > 0 else 0.0

        # Apply non-linear scaling to emphasize high-risk signals
        if raw_score > 0.7:
            scaled = 0.7 + (raw_score - 0.7) * 1.5
        elif raw_score > 0.5:
            scaled = 0.5 + (raw_score - 0.5) * 1.2
        else:
            scaled = raw_score

        return min(1.0, scaled)

    def _analyze_velocity(self, ctx: AnalysisContext) -> RiskSignal:
        """Analyze transaction velocity patterns."""
        cfg = self.config
        txn_1h = ctx.velocity_1h.get("txn_count", 0)
        txn_24h = ctx.velocity_24h.get("txn_count", 0)
        txn_7d = ctx.velocity_7d.get("txn_count", 0)

        if txn_1h >= cfg.velocity_1h_high:
            score = min(1.0, txn_1h / cfg.velocity_max_normalization)
            return RiskSignal(
                name="velocity",
                score=score,
                weight=cfg.weight_velocity,
                factor=ContributingFactor(
                    factor="velocity_1h",
                    weight=round(score * cfg.weight_velocity, 3),
                    description=f"High velocity: {txn_1h} transactions in last hour",
                ),
            )

        if txn_1h >= cfg.velocity_1h_moderate and txn_24h >= cfg.velocity_24h_high:
            score = min(1.0, txn_24h / 100.0)
            return RiskSignal(
                name="velocity",
                score=score,
                weight=cfg.weight_velocity,
                factor=ContributingFactor(
                    factor="velocity_24h",
                    weight=round(score * 0.20, 3),
                    description=f"Elevated velocity: {txn_24h} transactions in 24h",
                ),
            )

        if txn_7d > cfg.velocity_7d_high:
            return RiskSignal(
                name="velocity",
                score=0.3,
                weight=cfg.weight_velocity,
                factor=ContributingFactor(
                    factor="velocity_7d",
                    weight=0.03,
                    description=f"High weekly volume: {txn_7d} transactions",
                ),
            )

        score = 0.1 if txn_1h > 0 else 0.0
        return RiskSignal(name="velocity", score=score, weight=cfg.weight_velocity)

    def _analyze_device_sharing(self, ctx: AnalysisContext) -> RiskSignal:
        """Analyze device sharing patterns for fraud ring detection."""
        cfg = self.config
        device_count = len(ctx.device_accounts)

        if device_count <= 1:
            return RiskSignal(name="device", score=0.0, weight=cfg.weight_device)

        if device_count >= cfg.device_critical:
            return RiskSignal(
                name="device",
                score=1.0,
                weight=cfg.weight_device,
                factor=ContributingFactor(
                    factor="device_sharing_critical",
                    weight=0.30,
                    description=f"Critical: Device shared by {device_count} accounts",
                ),
            )

        if device_count >= cfg.device_high:
            return RiskSignal(
                name="device",
                score=0.8,
                weight=cfg.weight_device,
                factor=ContributingFactor(
                    factor="device_sharing_high",
                    weight=0.24,
                    description=f"High risk: Device shared by {device_count} accounts",
                ),
            )

        if device_count >= cfg.device_moderate:
            return RiskSignal(
                name="device",
                score=0.5,
                weight=cfg.weight_device,
                factor=ContributingFactor(
                    factor="device_sharing_medium",
                    weight=0.15,
                    description=f"Medium risk: Device shared by {device_count} accounts",
                ),
            )

        return RiskSignal(name="device", score=0.2, weight=cfg.weight_device)

    def _analyze_ip_risk(self, ctx: AnalysisContext) -> RiskSignal:
        """Analyze IP sharing and geographic risk."""
        cfg = self.config
        ip_count = len(ctx.ip_accounts)
        country = ctx.transaction.location.country

        ip_score, ip_factor = self._evaluate_ip_sharing(ip_count)
        geo_score, geo_factor = self._evaluate_country_risk(country)

        # Take the higher risk signal
        if geo_score > ip_score:
            return RiskSignal(
                name="ip",
                score=geo_score,
                weight=cfg.weight_ip,
                factor=geo_factor,
            )

        return RiskSignal(
            name="ip",
            score=ip_score,
            weight=cfg.weight_ip,
            factor=ip_factor,
        )

    def _evaluate_ip_sharing(
        self, ip_count: int
    ) -> Tuple[float, Optional[ContributingFactor]]:
        """Evaluate risk from IP address sharing."""
        cfg = self.config

        if ip_count <= 1:
            return 0.0, None

        if ip_count >= cfg.ip_critical:
            return 0.9, ContributingFactor(
                factor="ip_sharing_critical",
                weight=0.18,
                description=f"IP shared by {ip_count} accounts",
            )

        if ip_count >= cfg.ip_high:
            return 0.6, ContributingFactor(
                factor="ip_sharing_high",
                weight=0.12,
                description=f"IP shared by {ip_count} accounts",
            )

        if ip_count >= cfg.ip_moderate:
            return 0.3, ContributingFactor(
                factor="ip_sharing_medium",
                weight=0.06,
                description=f"IP shared by {ip_count} accounts",
            )

        return 0.1, None

    def _evaluate_country_risk(
        self, country: str
    ) -> Tuple[float, Optional[ContributingFactor]]:
        """Evaluate geographic risk based on country."""
        if country in self.config.high_risk_countries:
            return 0.7, ContributingFactor(
                factor="high_risk_country",
                weight=0.14,
                description=f"Transaction from high-risk country: {country}",
            )
        return 0.0, None

    def _analyze_amount_patterns(self, ctx: AnalysisContext) -> RiskSignal:
        """Analyze transaction amount for suspicious patterns."""
        cfg = self.config
        amount = ctx.transaction.amount

        # Check for structuring pattern (amounts just under reporting threshold)
        if cfg.structuring_lower <= amount <= cfg.structuring_upper:
            return self._evaluate_structuring(ctx, amount)

        # Check for unusually large transactions
        if amount > cfg.large_amount:
            return self._evaluate_large_amount(ctx, amount)

        # Check for micro-transactions (possible testing)
        if amount < cfg.micro_amount:
            return RiskSignal(
                name="amount",
                score=0.3,
                weight=cfg.weight_amount,
                factor=ContributingFactor(
                    factor="micro_transaction",
                    weight=0.06,
                    description="Micro-transaction possibly for testing",
                ),
            )

        return RiskSignal(name="amount", score=0.0, weight=cfg.weight_amount)

    def _evaluate_structuring(
        self, ctx: AnalysisContext, amount: float
    ) -> RiskSignal:
        """Evaluate potential structuring pattern."""
        cfg = self.config
        amounts_24h = ctx.velocity_24h.get("amounts", [])

        if not amounts_24h:
            return RiskSignal(name="amount", score=0.3, weight=cfg.weight_amount)

        structuring_count = sum(
            1
            for a in amounts_24h
            if cfg.structuring_lower <= a <= cfg.structuring_upper
        )

        if structuring_count >= 3:
            return RiskSignal(
                name="amount",
                score=0.95,
                weight=cfg.weight_amount,
                factor=ContributingFactor(
                    factor="structuring_pattern",
                    weight=0.19,
                    description=f"Possible structuring: {structuring_count} transactions near $10K threshold",
                ),
            )

        if structuring_count >= 2:
            return RiskSignal(
                name="amount",
                score=0.7,
                weight=cfg.weight_amount,
                factor=ContributingFactor(
                    factor="structuring_suspected",
                    weight=0.14,
                    description="Suspected structuring pattern detected",
                ),
            )

        return RiskSignal(
            name="amount",
            score=0.4,
            weight=cfg.weight_amount,
            factor=ContributingFactor(
                factor="near_threshold",
                weight=0.08,
                description="Transaction amount near reporting threshold",
            ),
        )

    def _evaluate_large_amount(
        self, ctx: AnalysisContext, amount: float
    ) -> RiskSignal:
        """Evaluate risk from large transaction amounts."""
        cfg = self.config
        max_amount = ctx.account_history.get("max_amount")

        if max_amount and amount > max_amount * cfg.unusual_amount_multiplier:
            return RiskSignal(
                name="amount",
                score=0.6,
                weight=cfg.weight_amount,
                factor=ContributingFactor(
                    factor="unusual_large_amount",
                    weight=0.12,
                    description=f"Amount ${amount:,.2f} is 2x larger than account maximum",
                ),
            )

        if not max_amount:
            return RiskSignal(
                name="amount",
                score=0.4,
                weight=cfg.weight_amount,
                factor=ContributingFactor(
                    factor="large_amount_new_account",
                    weight=0.08,
                    description=f"Large amount ${amount:,.2f} on account with limited history",
                ),
            )

        return RiskSignal(name="amount", score=0.2, weight=cfg.weight_amount)

    def _analyze_timing(self, ctx: AnalysisContext) -> RiskSignal:
        """Analyze transaction timing patterns."""
        cfg = self.config
        txn_hour = ctx.transaction.timestamp.hour

        if txn_hour not in cfg.suspicious_hours:
            return RiskSignal(name="time", score=0.0, weight=cfg.weight_time)

        total_txns = ctx.account_history.get("total_txns", 0)
        has_established_history = total_txns > cfg.established_account_txn_count

        if has_established_history:
            return RiskSignal(
                name="time",
                score=0.5,
                weight=cfg.weight_time,
                factor=ContributingFactor(
                    factor="unusual_hour",
                    weight=0.05,
                    description=f"Transaction at unusual hour ({txn_hour}:00) for this account",
                ),
            )

        return RiskSignal(
            name="time",
            score=0.3,
            weight=cfg.weight_time,
            factor=ContributingFactor(
                factor="late_night_transaction",
                weight=0.03,
                description=f"Late night transaction at {txn_hour}:00",
            ),
        )


# Singleton instance
fraud_analyzer = FraudAnalyzer()
