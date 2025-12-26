"""Organization-scoped integration management.

This module provides organization-level management of integrations,
including access control, usage tracking, and quota management.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from ..core.models import (
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationStatus,
    IntegrationType,
    TouchpointType,
)


class OrganizationIntegrationSettings(BaseModel):
    """Settings for integrations at the organization level."""

    organization_id: UUID = Field(..., description="Organization ID")
    enabled_integration_types: list[IntegrationType] = Field(
        default_factory=lambda: list(IntegrationType),
        description="Enabled integration types",
    )
    max_instances_per_type: int = Field(
        default=50,
        description="Maximum instances per integration type",
    )
    max_total_instances: int = Field(
        default=200,
        description="Maximum total integration instances",
    )
    allowed_catalog_entries: list[UUID] = Field(
        default_factory=list,
        description="Allowed catalog entries (empty = all allowed)",
    )
    blocked_catalog_entries: list[UUID] = Field(
        default_factory=list,
        description="Blocked catalog entries",
    )
    require_approval_for_new: bool = Field(
        default=False,
        description="Require admin approval for new integrations",
    )
    auto_disable_on_error_count: int = Field(
        default=10,
        description="Auto-disable after this many consecutive errors",
    )


class IntegrationUsageMetrics(BaseModel):
    """Usage metrics for an integration instance."""

    instance_id: UUID = Field(..., description="Integration instance ID")
    organization_id: UUID = Field(..., description="Organization ID")
    total_executions: int = Field(default=0, description="Total action executions")
    successful_executions: int = Field(default=0, description="Successful executions")
    failed_executions: int = Field(default=0, description="Failed executions")
    total_duration_ms: int = Field(default=0, description="Total execution time in ms")
    last_execution_at: Optional[datetime] = Field(None, description="Last execution time")
    last_error_at: Optional[datetime] = Field(None, description="Last error time")
    consecutive_errors: int = Field(default=0, description="Consecutive error count")
    period_start: datetime = Field(
        default_factory=datetime.utcnow,
        description="Metrics period start",
    )


class OrganizationIntegrationManager:
    """Manager for organization-scoped integrations.

    Provides centralized management of all integrations within an organization
    including instance lifecycle, access control, and usage tracking.
    """

    def __init__(self, organization_id: UUID):
        """Initialize the organization integration manager.

        Args:
            organization_id: The organization ID
        """
        self._organization_id = organization_id
        self._settings = OrganizationIntegrationSettings(
            organization_id=organization_id
        )
        self._instances: dict[UUID, IntegrationInstance] = {}
        self._usage_metrics: dict[UUID, IntegrationUsageMetrics] = {}
        self._catalog_entries: dict[UUID, IntegrationCatalogEntry] = {}

    @property
    def organization_id(self) -> UUID:
        """Get the organization ID."""
        return self._organization_id

    @property
    def settings(self) -> OrganizationIntegrationSettings:
        """Get the organization settings."""
        return self._settings

    def update_settings(
        self,
        **kwargs: Any,
    ) -> OrganizationIntegrationSettings:
        """Update organization integration settings.

        Args:
            **kwargs: Settings to update

        Returns:
            Updated settings
        """
        for key, value in kwargs.items():
            if hasattr(self._settings, key):
                setattr(self._settings, key, value)
        return self._settings

    def can_create_instance(
        self,
        catalog_entry_id: UUID,
        integration_type: IntegrationType,
    ) -> tuple[bool, str]:
        """Check if a new instance can be created.

        Args:
            catalog_entry_id: The catalog entry ID
            integration_type: The integration type

        Returns:
            Tuple of (allowed, reason)
        """
        # Check if integration type is enabled
        if integration_type not in self._settings.enabled_integration_types:
            return False, f"Integration type {integration_type.value} is disabled"

        # Check if catalog entry is blocked
        if catalog_entry_id in self._settings.blocked_catalog_entries:
            return False, "This integration is blocked for your organization"

        # Check if catalog entry is allowed (if allowlist is set)
        if (
            self._settings.allowed_catalog_entries
            and catalog_entry_id not in self._settings.allowed_catalog_entries
        ):
            return False, "This integration is not in the allowed list"

        # Check instance limits
        type_count = sum(
            1
            for i in self._instances.values()
            if self._get_instance_type(i) == integration_type
        )
        if type_count >= self._settings.max_instances_per_type:
            return False, f"Maximum instances for {integration_type.value} reached"

        if len(self._instances) >= self._settings.max_total_instances:
            return False, "Maximum total instances reached"

        return True, "Allowed"

    def _get_instance_type(
        self,
        instance: IntegrationInstance,
    ) -> Optional[IntegrationType]:
        """Get the integration type for an instance."""
        entry = self._catalog_entries.get(instance.catalog_entry_id)
        if entry:
            return entry.integration_type
        return None

    def add_instance(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ) -> None:
        """Add an integration instance.

        Args:
            instance: The instance to add
            catalog_entry: The catalog entry for the instance
        """
        if instance.organization_id != self._organization_id:
            raise ValueError("Instance organization ID mismatch")

        self._instances[instance.id] = instance
        self._catalog_entries[instance.catalog_entry_id] = catalog_entry
        self._usage_metrics[instance.id] = IntegrationUsageMetrics(
            instance_id=instance.id,
            organization_id=self._organization_id,
        )

    def remove_instance(self, instance_id: UUID) -> bool:
        """Remove an integration instance.

        Args:
            instance_id: The instance ID

        Returns:
            True if removed
        """
        if instance_id not in self._instances:
            return False

        del self._instances[instance_id]
        if instance_id in self._usage_metrics:
            del self._usage_metrics[instance_id]
        return True

    def get_instance(self, instance_id: UUID) -> Optional[IntegrationInstance]:
        """Get an instance by ID."""
        return self._instances.get(instance_id)

    def list_instances(
        self,
        integration_type: Optional[IntegrationType] = None,
        status: Optional[IntegrationStatus] = None,
        environment: Optional[str] = None,
    ) -> list[IntegrationInstance]:
        """List instances with optional filters."""
        results = list(self._instances.values())

        if integration_type:
            results = [
                i for i in results if self._get_instance_type(i) == integration_type
            ]

        if status:
            results = [i for i in results if i.status == status]

        if environment:
            results = [i for i in results if i.environment == environment]

        return results

    def record_execution(
        self,
        instance_id: UUID,
        success: bool,
        duration_ms: int,
        error_message: Optional[str] = None,
    ) -> None:
        """Record an action execution.

        Args:
            instance_id: The instance ID
            success: Whether execution succeeded
            duration_ms: Execution duration in milliseconds
            error_message: Error message if failed
        """
        metrics = self._usage_metrics.get(instance_id)
        if not metrics:
            return

        metrics.total_executions += 1
        metrics.total_duration_ms += duration_ms
        metrics.last_execution_at = datetime.utcnow()

        if success:
            metrics.successful_executions += 1
            metrics.consecutive_errors = 0
        else:
            metrics.failed_executions += 1
            metrics.consecutive_errors += 1
            metrics.last_error_at = datetime.utcnow()

            # Auto-disable on too many errors
            if metrics.consecutive_errors >= self._settings.auto_disable_on_error_count:
                instance = self._instances.get(instance_id)
                if instance:
                    instance.status = IntegrationStatus.ERROR
                    instance.error_message = (
                        f"Auto-disabled after {metrics.consecutive_errors} consecutive errors. "
                        f"Last error: {error_message}"
                    )

    def get_usage_metrics(
        self,
        instance_id: UUID,
    ) -> Optional[IntegrationUsageMetrics]:
        """Get usage metrics for an instance."""
        return self._usage_metrics.get(instance_id)

    def get_aggregate_metrics(self) -> dict[str, Any]:
        """Get aggregate metrics for the organization."""
        total_instances = len(self._instances)
        active_instances = sum(
            1
            for i in self._instances.values()
            if i.status == IntegrationStatus.ACTIVE
        )
        error_instances = sum(
            1
            for i in self._instances.values()
            if i.status == IntegrationStatus.ERROR
        )

        total_executions = sum(m.total_executions for m in self._usage_metrics.values())
        successful_executions = sum(
            m.successful_executions for m in self._usage_metrics.values()
        )
        total_duration_ms = sum(
            m.total_duration_ms for m in self._usage_metrics.values()
        )

        # Group by type
        by_type: dict[str, int] = {}
        for instance in self._instances.values():
            int_type = self._get_instance_type(instance)
            if int_type:
                type_name = int_type.value
                by_type[type_name] = by_type.get(type_name, 0) + 1

        return {
            "total_instances": total_instances,
            "active_instances": active_instances,
            "error_instances": error_instances,
            "instances_by_type": by_type,
            "total_executions": total_executions,
            "successful_executions": successful_executions,
            "success_rate": (
                successful_executions / total_executions
                if total_executions > 0
                else 0.0
            ),
            "total_duration_ms": total_duration_ms,
            "avg_duration_ms": (
                total_duration_ms / total_executions if total_executions > 0 else 0
            ),
        }

    def find_instances_for_touchpoint(
        self,
        touchpoint_type: TouchpointType,
        touchpoint_id: UUID,
    ) -> list[IntegrationInstance]:
        """Find all instances bound to a specific touchpoint.

        Args:
            touchpoint_type: Type of touchpoint
            touchpoint_id: ID of the touchpoint

        Returns:
            List of bound instances
        """
        results = []
        for instance in self._instances.values():
            for binding in instance.touchpoint_bindings:
                if (
                    binding.touchpoint_type == touchpoint_type
                    and binding.touchpoint_id == touchpoint_id
                    and binding.enabled
                ):
                    results.append(instance)
                    break
        return results
