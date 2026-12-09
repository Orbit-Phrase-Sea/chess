"""Pieces module.

All pieces are defined here.
"""

from __future__ import annotations

from pygame.surface import Surface

from constants import Position
import player


class Piece:
    """Base class for other pieces to inherit from."""

    def __init__(
        self,
        color: str,
        initial_position: Position,
        img_filename: str='',
    ) -> None:
        """Initialize a Piece object."""
        if color not in ['w', 'b']:
            raise ValueError('color must be "w" or "b"')

        if (
            not 0 <= initial_position[0] < 8
            or not 0 <= initial_position[1] < 8
        ):
            raise ValueError(
                'The elements of initial_position must be in [0, 7] exclusively'
            )

        self.color: str = color
        self.position: Position = initial_position
        self.img_filename: str = img_filename
        self.selected: bool = False
        self._move_count: int = 0
        self.img: Surface | None = None


    def move(
        self,
        player_1: player.Player,
        player_2: player.Player,
        position: Position,
    ) -> int:
        """Move to position and return 0 if the move was performed, else 1."""
        if (
            not self.is_selected()
            or position not in self.find_legal_moves(player_1, player_2, self.color)
        ):
            return 1

        self.set_position(position)
        self._move_count += 1
        return 0


    def find_legal_moves(
        self,
        player_1: player.Player,
        player_2: player.Player,
        color_to_move: str,
    ) -> list[Position]:
        """Return a list containing the positions that are legal to move to."""
        if color_to_move != 'b' and color_to_move != 'w':
            raise ValueError('color_to_move must be "w" or "b"')

        return []


    def find_protected_squares(
        self,
        player_1: player.Player,
        player_2: player.Player,
    ) -> list[Position]:
        """Return a list containing the positions the piece currently protects."""
        if player_1.get_color() == player_2.get_color():
            raise ValueError('players must be of different color')

        return []


    def filter_friendly_fire(
        self,
        moves: list[Position],
        ally: player.Player,
    ) -> list[Position]:
        """Filter out moves that capture friendly pieces."""
        if ally.get_color() != self.color:
            raise ValueError('ally must be of the same color')

        ally_piece_pos = [piece.get_position() for piece in ally.get_piece_objects()]
        filtered = []
        for move in moves:
            if move in ally_piece_pos:
                continue
            filtered.append(move)

        return filtered


    def check_for_checks(
        self,
        *,
        ally: player.Player,
        opponent: player.Player,
        position: Position,
        color_to_move: str,
    ) -> bool:
        """Return True if moving to position puts ally in check, else return False."""
        if self.color != color_to_move:
            return False

        position_bak = self.get_position()
        self.set_position(position)

        captured_piece, captured_idx = None, None
        for idx, piece in enumerate(opponent.get_piece_objects()):
            if self.position == piece.get_position():
                captured_idx = idx
                captured_piece = opponent.get_piece_objects().pop(idx)

        king_position = ally.get_king().get_position()
        for opponent_piece in opponent.get_piece_objects():

            if opponent_piece.get_position() == self.position:
                continue

            if king_position in opponent_piece.find_legal_moves(ally,
                                                                opponent,
                                                                color_to_move):
                self.set_position(position_bak)
                if captured_idx is not None:
                    opponent.get_piece_objects().insert(captured_idx, captured_piece)
                return True

        self.set_position(position_bak)
        if captured_idx is not None:
            opponent.get_piece_objects().insert(captured_idx, captured_piece)
        return False


    def _filter_for_checks(
        self,
        *,
        ally: player.Player,
        opponent: player.Player,
        color_to_move: str,
        moves: list,
    ) -> list[Position]:
        """Filter moves and return the ones that don't put ally in check."""
        filtered_moves = []
        for move in moves:
            if self.check_for_checks(ally=ally,
                                     opponent=opponent,
                                     position=move,
                                     color_to_move=color_to_move):
                continue
            filtered_moves.append(move)

        return filtered_moves


    def ally_opponent(
        self,
        player_1: player.Player,
        player_2: player.Player,
        ) -> tuple[player.Player, player.Player]:
        """Take two players and return tuple(ally, opponent)."""
        if player_1.get_color() == self.color:
            return player_1, player_2

        return player_2, player_1


    def is_selected(self) -> bool:
        """Return True if the piece is currently selected, else False."""
        return self.selected


    def set_move_count(self, value: int) -> None:
        """Set the _move_count attribute.

        Useful for move undo and castles.
        """
        if value < 0:
            raise ValueError("The move count cannot be negative")
        self._move_count = value


    def get_move_count(self) -> int:
        """Return the number of moves the piece has performed."""
        return self._move_count


    def has_moved(self) -> bool:
        """Return True if the piece has moved from its starting position."""
        return bool(self._move_count)


    def set_img_filename(self, filename: str) -> None:
        """Set the image filename of the piece."""
        self.img_filename = filename


    def get_img_filename(self) -> str:
        """Return the filename of the piece image to use."""
        return self.img_filename


    def set_img(self, img_object: Surface) -> None:
        """Set the image of the piece."""
        self.img = img_object


    def get_img(self) -> Surface | None:
        """Return the saved piece image object."""
        return self.img


    def set_position(self, position: Position) -> None:
        """Set self.position to position."""
        self.position = position


    def get_position(self) -> Position:
        """Return current position."""
        return self.position


    def set_selected(self, selected: bool) -> None:
        """Set the selected state of the piece."""
        self.selected = selected


    def get_color(self) -> str:
        """Return the color of the piece."""
        return self.color


class King(Piece):
    """King class that inherits from Piece."""

    def find_protected_squares(
        self,
        player_1: player.Player,
        player_2: player.Player,
    ) -> list[Position]:
        """Return a list containing the positions the piece currently protects."""
        protected_sq = super().find_protected_squares(player_1, player_2)

        for i in range(-1, 2):
            for j in range(-1, 2):
                if i == j == 0:
                    continue

                move = (self.position[0] + i, self.position[1] + j)

                if move[0] < 0 or move[1] < 0 or move[0] > 7 or move[1] > 7:
                    continue

                protected_sq.append(move)

        return protected_sq


    def find_legal_moves(
        self,
        player_1: player.Player,
        player_2: player.Player,
        color_to_move: str,
    ) -> list[Position]:
        """Return a list containing the positions that are legal to move to."""
        super().find_legal_moves(player_1, player_2, color_to_move)
        legal_moves = self.find_protected_squares(player_1, player_2)
        ally, opponent = self.ally_opponent(player_1, player_2)


        legal_moves = self.filter_friendly_fire(legal_moves, ally)

        if color_to_move == self.color:
            if self.castles_legality_check(ally=ally, opponent=opponent, side='k'):
                legal_moves.append((self.position[0]+2, self.position[1]))
            if self.castles_legality_check(ally=ally, opponent=opponent, side='q'):
                legal_moves.append((self.position[0]-2, self.position[1]))

        return self._filter_for_checks(ally=ally,
                                       opponent=opponent,
                                       color_to_move=color_to_move,
                                       moves=legal_moves)


    def castles_legality_check(
        self,
        *,
        ally: player.Player,
        opponent: player.Player,
        side: str,
    ) -> bool:
        """Return True if castles towards side is legal, else False.

        side can be 'k' for a kingside castles legality check
        or 'q' for a queenside check
        """
        if side not in ['k', 'q']:
            raise ValueError("side must be 'k' or 'q'")

        if self.has_moved():
            return False

        rank = 0 if self.color == 'b' else 7
        rook_check_passed = False
        if side == 'k':
            king_path = [(5, rank), (6, rank)]
            empty_positions = king_path
            rook_x = 7
        else:
            king_path = [(3, rank), (2, rank)]
            empty_positions = king_path + [(1, rank)]
            rook_x = 0

        for piece in ally.get_piece_objects()+opponent.get_piece_objects():
            if piece.get_position() in empty_positions:
                return False
            if (
                piece.get_color() == self.color
                and piece.get_position() == (rook_x, rank)
                and type(piece) is Rook
            ):
                if not piece.has_moved():
                    rook_check_passed = True

        if not rook_check_passed:
            return False

        for piece in opponent.get_piece_objects():
            if type(piece) is Pawn:
                protected_squares = piece.find_protected_squares(ally, opponent)
            else:
                protected_squares = piece.find_legal_moves(ally, opponent, self.color)
            for position in king_path + [(4, rank)]:
                if position in protected_squares:
                    return False

        return True


class Bishop(Piece):
    """Bishop class that inherits from Piece."""

    def find_protected_squares(
        self,
        player_1: player.Player,
        player_2: player.Player,
    ) -> list[Position]:
        """Return a list containing the positions the piece currently protects."""
        protected_sq = super().find_protected_squares(player_1, player_2)

        all_piece_pos = [piece.get_position() for piece in player_1.get_piece_objects()]
        all_piece_pos += [
            piece.get_position() for piece in player_2.get_piece_objects()
        ]

        ranges_of_interest = [
                (range(self.position[0]+1, 8), range(self.position[1]+1, 8)),
                (range(self.position[0]+1, 8), range(self.position[1]-1, -1, -1)),
                (range(self.position[0]-1, -1, -1), range(self.position[1]+1, 8)),
                (range(self.position[0]-1, -1, -1), range(self.position[1]-1, -1, -1)),
                ]

        for range_i, range_j in ranges_of_interest:
            for i, j in zip(range_i, range_j):
                move = i, j
                if move == self.position:
                    continue
                if not 0 <= move[0] < 8 or not 0 <= move[1] < 8:
                    break

                if move in all_piece_pos:
                    protected_sq.append(move)
                    break

                protected_sq.append(move)

        return protected_sq


    def find_legal_moves(
        self,
        player_1: player.Player,
        player_2: player.Player,
        color_to_move: str,
    ) -> list[Position]:
        """Return a list containing the positions that are legal to move to."""
        super().find_legal_moves(player_1, player_2, color_to_move)
        legal_moves = self.find_protected_squares(player_1, player_2)
        ally, opponent = self.ally_opponent(player_1, player_2)

        legal_moves = self.filter_friendly_fire(legal_moves, ally)

        return self._filter_for_checks(ally=ally,
                                       opponent=opponent,
                                       color_to_move=color_to_move,
                                       moves=legal_moves)


class Rook(Piece):
    """Rook class that inherits from Piece."""

    def find_protected_squares(
        self,
        player_1: player.Player,
        player_2: player.Player,
    ) -> list[Position]:
        """Return a list containing the positions the piece currently protects."""
        protected_sq = super().find_protected_squares(player_1, player_2)

        min_x, max_x = 0, 7
        min_y, max_y = 0, 7

        all_piece_pos = [
            piece.get_position() for piece in player_1.get_piece_objects()
        ]
        all_piece_pos += [
            piece.get_position() for piece in player_2.get_piece_objects()
        ]

        for i in range(8):
            if i == self.position[0]:
                continue
            if (i, self.position[1]) in all_piece_pos:
                if i < self.position[0]:
                    min_x = i
                else:
                    max_x = i
                    break

        for i in range(8):
            if i == self.position[1]:
                continue
            if (self.position[0], i) in all_piece_pos:
                if i < self.position[1]:
                    min_y = i
                else:
                    max_y = i
                    break

        for i in range(min_x, max_x+1):
            if i == self.position[0]:
                continue
            protected_sq.append((i, self.position[1]))

        for i in range(min_y, max_y+1):
            if i == self.position[1]:
                continue
            protected_sq.append((self.position[0], i))

        return protected_sq


    def find_legal_moves(
        self,
        player_1: player.Player,
        player_2: player.Player,
        color_to_move: str,
    ) -> list[Position]:
        """Return a list containing the positions that are legal to move to."""
        super().find_legal_moves(player_1, player_2, color_to_move)
        legal_moves = self.find_protected_squares(player_1, player_2)
        ally, opponent = self.ally_opponent(player_1, player_2)

        legal_moves = self.filter_friendly_fire(legal_moves, ally)

        return self._filter_for_checks(ally=ally,
                                       opponent=opponent,
                                       color_to_move=color_to_move,
                                       moves=legal_moves)


class Knight(Piece):
    """Knight class that inherits from Piece."""

    def find_protected_squares(
        self,
        player_1: player.Player,
        player_2: player.Player,
    ) -> list[Position]:
        """Return a list containing the positions the piece currently protects."""
        protected_sq = super().find_protected_squares(player_1, player_2)

        for i, j in zip((-2, -2, -1, -1, 1, 1, 2, 2), (1, -1, 2, -2, 2, -2, 1, -1)):
            move = self.position[0] + i, self.position[1] + j
            if not 0 <= move[0] < 8 or not 0 <= move[1] < 8:
                continue

            protected_sq.append(move)

        return protected_sq


    def find_legal_moves(
        self,
        player_1: player.Player,
        player_2: player.Player,
        color_to_move: str,
    ) -> list[Position]:
        """Return a list containing the positions that are legal to move to."""
        super().find_legal_moves(player_1, player_2, color_to_move)
        legal_moves = self.find_protected_squares(player_1, player_2)
        ally, opponent = self.ally_opponent(player_1, player_2)

        legal_moves = self.filter_friendly_fire(legal_moves, ally)

        return self._filter_for_checks(ally=ally,
                                       opponent=opponent,
                                       color_to_move=color_to_move,
                                       moves=legal_moves)


class Pawn(Piece):
    """Pawn class that inherits from Piece."""

    def find_protected_squares(
        self,
        player_1: player.Player,
        player_2: player.Player,
    ) -> list[Position]:
        """Return a list containing the positions the piece currently protects."""
        direction = 1 if self.color == 'b' else -1
        positions = [
            (self.position[0]+1, self.position[1]+direction),
            (self.position[0]-1, self.position[1]+direction),
        ]
        protected_sq = []
        for pos in positions:
            if not 0 <= pos[0] < 8 or not 0 <= pos[1] < 8:
                continue
            protected_sq.append(pos)

        return protected_sq


    def find_legal_moves(
        self,
        player_1: player.Player,
        player_2: player.Player,
        color_to_move: str,
    ) -> list[Position]:
        """Return a list containing the positions that are legal to move to."""
        legal_moves = super().find_legal_moves(player_1, player_2, color_to_move)
        ally, opponent = self.ally_opponent(player_1, player_2)

        ally_piece_pos = [piece.get_position() for piece in ally.get_piece_objects()]
        opponent_piece_pos = [
            piece.get_position() for piece in opponent.get_piece_objects()
        ]

        direction = 1 if self.color == 'b' else -1

        en_passant_capturable = None
        if (
            opponent.get_move_history()
            and opponent.get_move_history()[-1].piece_move_count == 0
            and abs(
                opponent.get_move_history()[-1].new[1]
                - opponent.get_move_history()[-1].old[1]
            ) == 2
            and opponent.get_move_history()[-1].piece_type is Pawn
        ):
            en_passant_capturable = opponent.get_move_history()[-1].new

        if (
            color_to_move == self.get_color() # do not perform en-passant check it's not our turn.
            and en_passant_capturable is not None
            and en_passant_capturable[1] == self.position[1]
            and abs(en_passant_capturable[0]-self.position[0]) == 1
        ):
            for idx, piece in enumerate(opponent.get_piece_objects()): # Simulate capture en-passant.
                if piece.get_position() == en_passant_capturable:
                    captured_tmp = opponent.get_piece_objects().pop(idx)
                    break
            else: # No break
                assert False # This should not be reached.

            if not self.check_for_checks( # Check if capturing puts ally in check.
                ally=ally,
                opponent=opponent,
                position=(
                    en_passant_capturable[0],
                    self.position[1]+direction,
                ),
                color_to_move=color_to_move,
            ):
                legal_moves.append( # En-passant is possible, add the move.
                    (
                        en_passant_capturable[0],
                        self.position[1]+direction,
                    )
                )
            opponent.active_piece_list.append(captured_tmp) # Reset simulated capture.

        # Check forward moves
        possible_moves = [
                (self.position[0], self.position[1]+direction*1),
                (self.position[0], self.position[1]+direction*2),
                ]
        if possible_moves[0] not in ally_piece_pos + opponent_piece_pos:
            legal_moves.append(possible_moves[0])
            if (
                not self.has_moved()
                and self.position[1] == (1 if self.color == 'b' else 6)
                and possible_moves[1] not in ally_piece_pos + opponent_piece_pos
            ):
                legal_moves.append(possible_moves[1])

        # Check capture moves (not en-passant)
        possible_moves = [
                (self.position[0]+1, self.position[1]+direction*1),
                (self.position[0]-1, self.position[1]+direction*1)
                ]
        for move in possible_moves:
            if not -1 < move[0] < 8 or not -1 < move[1] < 8:
                continue

            if move in opponent_piece_pos:
                legal_moves.append(move)

        return self._filter_for_checks(ally=ally,
                                       opponent=opponent,
                                       color_to_move=color_to_move,
                                       moves=legal_moves)


class Queen(Rook, Bishop):
    """Queen class that inherits from Rook and Bishop."""

    pass

