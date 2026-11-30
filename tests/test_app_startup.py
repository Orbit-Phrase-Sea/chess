import pygame

from main import ChessApp


def test_app_init(pygame_cleanup):
    app = ChessApp()

    assert app.players['w'].get_color() == 'w'
    assert app.players['b'].get_color() == 'b'
    assert app.color_to_move == 'w'
    assert app.opponent_color == 'b'
    assert not app.game_over
    assert app.running
    assert app.display_change
    assert isinstance(app.board, pygame.surface.Surface)
    assert isinstance(app.check_indicator, pygame.surface.Surface)
    assert isinstance(app.clock, pygame.time.Clock)
    assert app.screen is not None

