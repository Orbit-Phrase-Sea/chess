import pytest

from pieces import Pawn
from pieces import Rook


@pytest.mark.parametrize('pawn_x', range(8))
@pytest.mark.parametrize('step', [1, 2])
def test_undo_first_move_pawn(players_setup, pawn_x, step):
    players, opponent_color = players_setup('default', 'w')

    players['w'].check_for_piece_selection((pawn_x, 6))
    piece = players['w'].get_selected_piece()
    players['w'].move_selected_piece(players['b'], (pawn_x, 6-step))

    players['w'].undo_last_move(players['b'])

    assert piece.get_position() == (pawn_x, 6)
    assert piece.get_move_count() == 0


@pytest.mark.parametrize('knight_x', [1, 6])
@pytest.mark.parametrize('step', [1, -1])
def test_undo_first_move_knight(players_setup, knight_x, step):
    players, opponent_color = players_setup('default', 'w')

    players['w'].check_for_piece_selection((knight_x, 7))
    piece = players['w'].get_selected_piece()
    players['w'].move_selected_piece(players['b'], (knight_x+step, 5))

    players['w'].undo_last_move(players['b'])

    assert piece.get_position() == (knight_x, 7)
    assert piece.get_move_count() == 0


def test_undo_castles(players_setup):
    players, opponent_color = players_setup('default', 'w')
    moves = [
        [(4, 6), (4, 4)], # e4
        [(4, 1), (4, 3)], # e5
        [(6, 7), (5, 5)], # Nf3
        [(1, 0), (2, 3)], # Nc6
        [(5, 7), (2, 4)], # Bc4
        [(5, 0), (2, 5)], # Bc5
        [(4, 7), (6, 7)], # O-O
    ]
    color = 'w'
    for move in moves:
        players[color].check_for_piece_selection(move[0])
        players[color].move_selected_piece(players[opponent_color], move[0])
        color = opponent_color
        opponent_color = 'w' if color == 'b' else 'b'

    players['w'].undo_last_move(players['b'])

    for rook in players['w'].get_piece_objects():
        if rook.get_position() == (7, 7):
            break
    else: # No break
        # This should not be reached
        assert False

    assert not players['w'].get_king().has_moved()
    assert players['w'].get_king().get_position() == (4, 7)
    assert not rook.has_moved()
    assert rook.get_position() == (7, 7)


@pytest.mark.parametrize('color_to_capture', ['w', 'b'])
@pytest.mark.parametrize('pawn_x', range(7))
def test_undo_en_passant(players_setup, pawn_x, color_to_capture):
    players, opponent_color = players_setup('king', color_to_capture)
    rank = 3 if color_to_capture == 'w' else 4
    direction = 1 if color_to_capture == 'b' else -1

    pawn = Pawn(color_to_capture, (pawn_x, rank))
    enemy_pawn = Pawn(opponent_color, (pawn_x+1, rank+direction*2))

    players[color_to_capture].add_piece(pawn, players[opponent_color])
    players[opponent_color].add_piece(enemy_pawn, players[color_to_capture])

    players[opponent_color].check_for_piece_selection(enemy_pawn.get_position())
    players[opponent_color].move_selected_piece(
        players[color_to_capture],
        (pawn_x+1, rank),
    )

    players[color_to_capture].check_for_piece_selection(pawn.get_position())
    players[color_to_capture].move_selected_piece(
        players[opponent_color],
        (pawn_x+1, rank+direction),
    )

    en_passant_successful = (
        enemy_pawn not in players[opponent_color].get_piece_objects()
        and players['w'].get_move_history()[-1].captured_en_passant is not None
    )

    players[color_to_capture].undo_last_move(players[opponent_color])

    for enemy_pawn in players[opponent_color].get_piece_objects():
        if type(enemy_pawn) is Pawn:
            break

    assert en_passant_successful
    assert pawn.get_position() == (pawn_x, rank)
    assert enemy_pawn.get_move_count() == 1
    assert enemy_pawn in players[opponent_color].get_piece_objects()
    assert enemy_pawn.get_position() == (pawn_x+1, rank)


@pytest.mark.parametrize('color_to_move', ['w', 'b'])
@pytest.mark.parametrize('promotion_id', range(1, 5))
def test_undo_promotion(players_setup, promotion_id, color_to_move):
    players, opponent_color = players_setup('king', color_to_move)
    rank = 1 if color_to_move == 'w' else 6
    diraction = 1 if color_to_move == 'b' else -1

    pawn = Pawn(color_to_move, (0, rank))
    players[color_to_move].add_piece(pawn, players[opponent_color])

    players[color_to_move].check_for_piece_selection(pawn.get_position())
    players[color_to_move].move_selected_piece(players[opponent_color], (0, rank+diraction))
    new_piece = players[color_to_move].promote(promotion_id, players[opponent_color])
    players[color_to_move].undo_last_move(players[opponent_color])

    for pawn in players[color_to_move].get_piece_objects():
        if pawn.get_position() == (0, rank):
            break

    assert new_piece not in players[color_to_move].get_piece_objects()
    assert type(pawn) is Pawn
    assert pawn.get_position() == (0, rank)


@pytest.mark.parametrize('color_to_capture', ['w', 'b'])
def test_undo_captures(players_setup, color_to_capture):
    players, opponent_color = players_setup('king', color_to_capture)

    piece = Rook(color_to_capture, (0, 4))
    enemy_piece = Rook(opponent_color, (3, 4))

    players[color_to_capture].add_piece(piece, players[opponent_color])
    players[opponent_color].add_piece(enemy_piece, players[color_to_capture])

    players[color_to_capture].check_for_piece_selection(piece.get_position())
    players[color_to_capture].move_selected_piece(
        players[opponent_color],
        enemy_piece.get_position(),
    )
    captured_successful = (
        enemy_piece not in players[opponent_color].get_piece_objects()
        and players['w'].get_move_history()[-1].captured is type(enemy_piece)
    )

    players[color_to_capture].undo_last_move(players[opponent_color])

    for enemy_piece in players[opponent_color].get_piece_objects():
        if type(enemy_piece) is Rook:
            break

    assert captured_successful
    assert enemy_piece in players[opponent_color].get_piece_objects()
    assert piece.get_position() == (0, 4)

