"""
Aphelion Backend
Main backend package for Instagram & LinkedIn automation
"""

__version__ = "1.0.0"
__author__ = "Aphelion Team"
__description__ = "AI-powered multi-platform social media automation agent"

from backend.utils import aws_secrets as _aws_secrets

_aws_secrets.load()  # Lambda: pull app settings from Secrets Manager before anything reads them
