"""
Custom Transformation Functions Registry and Execution Engine.
"""

import logging
from collections.abc import Callable
from typing import Any

from app.services.integration.transformation.config import CustomTransformConfig

logger = logging.getLogger(__name__)

_TRANSFORM_REGISTRY: dict[str, Callable[..., Any]] = {}


def register_transform_function(name: str):
    """
    Decorator to register a custom python transformation function.

    Example:
        @register_transform_function("normalize_mrn")
        def normalize_mrn(value: str) -> str:
            return value.upper().replace("-", "")
    """
    def decorator(fn: Callable[..., Any]):
        _TRANSFORM_REGISTRY[name] = fn
        logger.info("Registered custom transform function '%s'", name)
        return fn
    return decorator


class CustomTransformRegistry:
    """
    Execution engine for custom transformation functions.
    """

    @classmethod
    def get_function(cls, name: str) -> Callable[..., Any]:
        """Retrieve registered custom function by identifier."""
        if name not in _TRANSFORM_REGISTRY:
            raise KeyError(f"Custom transform function '{name}' is not registered.")
        return _TRANSFORM_REGISTRY[name]

    @classmethod
    def execute(cls, record: dict[str, Any], config: CustomTransformConfig) -> Any:
        """
        Execute custom transform function against record inputs.

        :param record: In-flight record dictionary.
        :param config: CustomTransformConfig payload.
        :return: Transformed output value.
        """
        fn = cls.get_function(config.function_name)
        inputs = [record.get(f) for f in config.source_fields]
        return fn(*inputs, **config.params)


# Built-in sample custom transform functions
@register_transform_function("strip_and_uppercase")
def strip_and_uppercase(val: Any) -> str:
    """Strip whitespace and convert string to uppercase."""
    return str(val).strip().upper() if val is not None else ""


@register_transform_function("mask_ssn")
def mask_ssn(ssn: Any) -> str:
    """Mask social security number leaving only last 4 digits."""
    if not ssn:
        return ""
    clean = str(ssn).replace("-", "").strip()
    if len(clean) >= 4:
        return f"XXX-XX-{clean[-4:]}"
    return "XXX-XX-XXXX"
