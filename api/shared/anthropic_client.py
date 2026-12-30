"""One Anthropic client per worker; the key comes from ANTHROPIC_API_KEY (a Key Vault reference)."""
import anthropic

_client = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client
