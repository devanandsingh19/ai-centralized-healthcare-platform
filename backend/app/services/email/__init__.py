"""
Email Services Package — BaseEmailProvider & ConsoleEmailProvider.
"""

from app.services.email.base import BaseEmailProvider
from app.services.email.console import ConsoleEmailProvider

__all__ = [
    "BaseEmailProvider",
    "ConsoleEmailProvider",
]
