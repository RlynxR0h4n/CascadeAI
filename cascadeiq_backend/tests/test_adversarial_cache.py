"""
Phase 8 — Adversarial cache test.

Verifies:
  - First call computes fresh result (from_cache=False)
  - Second call within TTL returns cached result (from_cache=True)
  - Cached result is a copy (not the same object)
"""

import pytest


@pytest.mark.asyncio
async def test_adversarial_cache_hit(base_graph):
    """Second call within TTL should return cached result."""
    from services.adversarial_service import get_adversarial_analysis

    # First call — computes fresh
    result_a = await get_adversarial_analysis(base_graph)
    assert result_a.from_cache is False

    # Second call — should hit cache
    result_b = await get_adversarial_analysis(base_graph)
    assert result_b.from_cache is True


@pytest.mark.asyncio
async def test_adversarial_cache_returns_copy(base_graph):
    """Cached response must be a copy, not the same object."""
    from services.adversarial_service import get_adversarial_analysis

    result_a = await get_adversarial_analysis(base_graph)
    result_b = await get_adversarial_analysis(base_graph)

    # Must be different objects (model_copy returns a new instance)
    assert result_a is not result_b
