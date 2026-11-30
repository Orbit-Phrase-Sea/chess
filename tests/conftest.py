"""Fixtures and configs for tests."""

import os
from collections.abc import Callable

# Let Pygame run without a real display
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
import pytest

from player import Player


@pytest.fixture
def players_setup() -> Callable[[str, str], tuple[dict[str, Player], str]]:
    """Return a function that takes the arguments: piece_setup, color_to_move."""
    def _player_setup(
            piece_setup: str,
            color_to_move: str='w',
    ) -> tuple[dict[str, Player], str]:
        """Return tuple(players, opponent_color, pawn_diraction)."""
        return (
                { # players dict
                'w': Player('w', piece_setup=piece_setup),
                'b': Player('b', piece_setup=piece_setup),
                },
                'w' if color_to_move == 'b' else 'b', # opponent color
                )
    return _player_setup


@pytest.fixture
def pygame_cleanup():
    """Clean up pygame launch."""
    yield
    pygame.quit()

