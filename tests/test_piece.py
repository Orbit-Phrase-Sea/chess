import pytest

from pieces import King
from pieces import Queen
from pieces import Rook
from pieces import Bishop
from pieces import Knight
from pieces import Pawn


@pytest.mark.parametrize('piece_type', [King, Queen, Rook, Bishop, Knight, Pawn])
@pytest.mark.parametrize('color', ['w', 'b'])
@pytest.mark.parametrize('file', [-1, 8])
@pytest.mark.parametrize('rank', [-1, 8])
def test_piece_init(piece_type, color, file, rank):
    with pytest.raises(ValueError):
        piece_type(color, (file, rank))


@pytest.mark.parametrize('piece_type', [King, Queen, Rook, Bishop, Knight, Pawn])
@pytest.mark.parametrize('color', ['w', 'b'])
def  test_piece_has_moved(players_setup, color, piece_type):
    players, opponent_color = players_setup('king', color)
    if piece_type is King:
        piece = players[color].get_king()
    else:
        piece = piece_type(color, (1, 4))
        players[color].add_piece(piece, players[opponent_color])

    players[color].check_for_piece_selection(piece.get_position())
    has_moved_with_no_move = piece.has_moved()
    move_count_0 = piece.get_move_count()
    players[color].move_selected_piece(
        players[opponent_color],
        piece.find_legal_moves(players['w'], players['b'], color)[0],
    )
    has_moved_with_one_move = piece.has_moved()
    move_count_1 = piece.get_move_count()
    players[color].check_for_piece_selection(piece.get_position())
    players[color].move_selected_piece(
        players[opponent_color],
        piece.find_legal_moves(players['w'], players['b'], color)[0],
    )

    assert not has_moved_with_no_move
    assert move_count_0 == 0
    assert has_moved_with_one_move
    assert move_count_1 == 1
    assert piece.has_moved()
    assert piece.get_move_count() == 2

