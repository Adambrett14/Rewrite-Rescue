"""Typed provider failures. Adapters raise these; the app shows them plainly.

The demo adapter never raises. HTTP-backed adapters (M3b) map transport and
API failures onto this small hierarchy.
"""


class ProviderError(Exception):
    """Base: any failure while a provider handles a revision request."""


class AuthenticationError(ProviderError):
    """Key or credentials rejected by the provider."""


class RateLimitError(ProviderError):
    """Provider throttled the request; retry later."""


class ProviderUnavailableError(ProviderError):
    """Network unreachable, timeout, or a 5xx from the provider."""


class ResponseFormatError(ProviderError):
    """Provider replied, but not in the contract shape we require."""
