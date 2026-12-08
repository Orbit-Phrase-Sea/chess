import pytest
import pygame

from main import ChessApp


@pytest.mark.parametrize('blacktype', ['h', 'r'])
@pytest.mark.parametrize('whitetype', ['h', 'r'])
def test_app_init(pygame_cleanup, blacktype, whitetype):
    app = ChessApp(white_type=whitetype, black_type=blacktype, first_init=True)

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
    assert app.black_type == blacktype
    assert app.white_type == whitetype

