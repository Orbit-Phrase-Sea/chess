"""Player module.

All players are defined here.
"""

from __future__ import annotations
from dataclasses import dataclass
from dataclasses import replace
import random

from pieces import King
from pieces import Queen
from pieces import Rook
from pieces import Bishop
from pieces import Knight
from pieces import Pawn
from pieces import Piece
from constants import Position


@dataclass(slots=True, frozen=True)
class MoveSnap:
    """Immutable move snapshot."""

    old: Position
    new: Position
    piece_type: type[Piece]
    piece_move_count: int
    captured: type[Piece] | None = None
    captured_move_count: int | None = None
    promoted_to: type[Piece] | None = None
    castled: bool = False
    captured_en_passant: Position | None = None


class Player:
    """Fully functional Player class."""

    # Piece symbols for algebraic notation
    piece_symbol: dict[type[Piece], str] = {
        King : 'K',
        Queen : 'Q',
        Bishop : 'B',
        Rook : 'R',
        Knight : 'N',
        Pawn : '',
    }

    # Shared by both players so the full game record is kept in one place
    move_history_algebraic: list[str] = []
    move_history: list[MoveSnap] = []


    def __init__(self, color: str, piece_setup: str='default') -> None:
        """Initialize Player."""
        if color != 'b' and color != 'w':
            raise ValueError('color must be "w" or "b"')

        if piece_setup not in ['default', 'king', 'empty']:
            raise ValueError('piece_setup must be one of: "default", "king", "empty"')

        self.color: str = color
        self.selected_piece: Piece | None = None
        self.king: King | None = None
        self.active_piece_list: list[Piece] = []

        rank = 0 if color == 'b' else 7
        if piece_setup == 'default' or piece_setup == 'king':
            self.king = King(
                color,
                initial_position=(4, rank),
                img_filename=color+'K.svg',
            )
            self.active_piece_list.append(self.king)
        if piece_setup == 'default':
            self.active_piece_list += [
                                        Bishop(self.color,
                                               initial_position=(2, rank),
                                               img_filename=color+'B.svg',
                                               ),
                                        Bishop(self.color,
                                               initial_position=(5, rank),
                                               img_filename=color+'B.svg',
                                               ),
                                        Knight(self.color,
                                               initial_position=(1, rank),
                                               img_filename=color+'N.svg',
                                               ),
                                        Knight(self.color,
                                               initial_position=(6, rank),
                                               img_filename=color+'N.svg',
                                               ),
                                        Rook(color,
                                             initial_position=(0, rank),
                                             img_filename=color+'R.svg',
                                             ),
                                        Rook(color,
                                             initial_position=(7, rank),
                                             img_filename=color+'R.svg',
                                             ),
                                        Queen(color,
                                              initial_position=(3, rank),
                                              img_filename=color+'Q.svg',
                                              ),
                                    ]
            self.active_piece_list += [
                Pawn(
                    self.color,
                    initial_position=(i, 6 if rank==7 else 1),
                    img_filename=color+'P.svg',
                ) for i in range(8)
            ]


    def check_for_piece_selection(self, position: Position) -> bool:
        """Check if a piece can be selected at position.

        If a selection is possible, set attributes accordingly and return True.
        Otherwise, clear previous selection if it exists and return False.
        """
        for piece in self.get_piece_objects():
            if (
                piece.get_position()[0] == position[0]
                and piece.get_position()[1] == position[1]
            ):
                if piece is self.selected_piece:
                    self.selected_piece = None
                    piece.set_selected(False)
                    return False

                if not piece.is_selected() and self.has_selected_piece():
                    self.selected_piece.set_selected(False)
                    self.selected_piece = piece
                    self.selected_piece.set_selected(True)
                    return True

                piece.set_selected(True)
                self.selected_piece = piece
                return True

        return False


    def move_selected_piece(self, opponent: Player, position: Position) -> bool:
        """Move selected_piece to position if the move is legal.

        Perform resulting captures.
        Handle castles.
        Handle en-passant (both captures and setup).
        Return True if the move happened otherwise False.
        """
        if opponent.get_color() == self.color:
            raise ValueError("opponent.color cannot be the same as self.color")

        if self.selected_piece is None:
            return False

        move_log = MoveSnap(
            old=self.selected_piece.get_position(),
            new=position,
            piece_type=type(self.selected_piece),
            piece_move_count=self.selected_piece.get_move_count()
        )
        move_log_algebraic = self.piece_symbol[type(self.selected_piece)]
        if move_log_algebraic != 'K':
            move_log_algebraic += (
                chr(97+self.selected_piece.get_position()[0])
                + str(8-self.selected_piece.get_position()[1])
            )

        if move_log_algebraic[0] in 'QRBN':
            move_log_algebraic = self.algebraic_verbosity_cleanup(
                move_log_algebraic,
                self.selected_piece,
                position,
                opponent,
            )

        moved = not self.selected_piece.move(self, opponent, position)
        self.selected_piece.set_selected(False)

        if not moved:
            self.selected_piece = None
            return False

        direction = 1 if self.color == 'b' else -1
        for piece_idx, piece in  enumerate(opponent.get_piece_objects()):
            if ( # Captured a piece
                piece.get_position() == self.selected_piece.get_position()
                or ( # Captured en-passant
                    piece.get_move_count() == 1
                    and type(self.selected_piece) is Pawn
                    and type(piece) is Pawn
                    and self.move_history
                    and self.move_history[-1].new == piece.get_position()
                    and piece.get_position()[1] == (3 if self.color == 'w' else 4)
                    and piece.get_position() == (position[0], position[1]-direction)
                )
            ):
                move_log_algebraic += 'x'
                move_log = replace(
                    move_log,
                    captured_move_count = piece.get_move_count(),
                    captured = type(piece),
                )
                if piece.get_position() == (position[0], position[1]-direction):
                    move_log = replace(
                        move_log,
                        captured_en_passant = piece.get_position()
                    )
                opponent.get_piece_objects().pop(piece_idx)
                break

        move_log_algebraic += (
                chr(97+position[0])
                + str(8-position[1])
        )

        # Castles
        k_rook, q_rook = None, None
        if (
            type(self.selected_piece) is King
            and abs(position[0] - move_log.old[0]) == 2
        ):
            for piece in self.active_piece_list:
                if type(piece) is Rook and not piece.has_moved():
                    if piece.get_position()[0] == 0:
                        q_rook = piece
                    elif piece.get_position()[0] == 7:
                        k_rook = piece
        if (
            self.selected_piece is self.king
            and position[0] - move_log.old[0] == 2
        ):
            k_rook.set_position((5, k_rook.get_position()[1]))
            k_rook.set_move_count(1)
            move_log = replace(move_log, castled = True)
            move_log_algebraic = 'O-O'
        if (
            self.selected_piece is self.king
            and move_log.old[0] - position[0] == 2
        ):
            q_rook.set_position((3, q_rook.get_position()[1]))
            q_rook.set_move_count(1)
            move_log = replace(move_log, castled = True)
            move_log_algebraic = 'O-O-O'

        if move_log_algebraic[0] not in 'KQRBNO' and 'x' not in move_log_algebraic:
            # Shorten pawn notation (no captures)
            move_log_algebraic = move_log_algebraic[2:]
        elif move_log_algebraic[2] == 'x':
            # Shorten pawn notation (captures)
            move_log_algebraic = move_log_algebraic[0] + move_log_algebraic[2:]

        # Add check in algebraic notation.
        if opponent.get_king().check_for_checks(
            ally=opponent,
            opponent=self,
            position=opponent.get_king().get_position(),
            color_to_move=opponent.get_color(),
        ):
            move_log_algebraic += '+'
        self.move_history_algebraic.append(move_log_algebraic)
        self.move_history.append(move_log)
        self.selected_piece = None
        return True


    def undo_last_move(self, opponent: Player) -> bool:
        """Undo the last played move."""
        if opponent.get_color() == self.color:
            raise ValueError("opponent must be of different color")

        if not self.move_history:
            return False

        for piece in self.active_piece_list:
            if piece.get_position() == self.move_history[-1].new:
                break
        else: # No break
            raise RuntimeWarning(
                "No piece found at the position indicated be the latest move snapshot"
            )

        opponent.remove_selection()
        self.remove_selection()

        # Reset moved piece position and move count
        piece.set_move_count(self.move_history[-1].piece_move_count)
        piece.set_position(self.move_history[-1].old)

        # Reset en-passant
        if self.move_history[-1].captured_en_passant is not None:
            captured_pawn = Pawn(
                opponent.get_color(),
                self.move_history[-1].captured_en_passant,
                img_filename=opponent.get_color()+'P.svg',
            )
            captured_pawn.set_move_count(1)
            opponent.add_piece(captured_pawn, self)

        # Reset castles
        elif self.move_history[-1].castled:
            if self.move_history[-1].new[1] == 2: # queen-side castles
                rook_new_x = 3
                rook_old_x = 0
            else: # king-side castles
                rook_new_x = 5
                rook_old_x = 7
            for rook in self.active_piece_list:
                if rook.get_position() == (rook_new_x, piece.get_position()[1]):
                    break
            else: # No break
                raise RuntimeWarning(
                    f'Expected rook at: {(rook_new_x, piece.get_position()[1])}'
                )
            rook.set_position((rook_old_x, piece.get_position()[1]))
            rook.set_move_count(0)

        # Reset promotion
        elif self.move_history[-1].promoted_to is not None:
            pawn = Pawn(
                self.color,
                piece.get_position(),
                img_filename=self.color+'P.svg',
            )
            pawn.set_move_count(piece.get_move_count())
            for idx, promoted_piece in enumerate(self.active_piece_list):
                if promoted_piece is piece:
                    self.active_piece_list.pop(idx)
                    break
            self.add_piece(pawn, opponent)

        # Reset simple captures
        if (
            self.move_history[-1].captured is not None
            and self.move_history[-1].captured_en_passant is None
        ):
            captured_piece = self.move_history[-1].captured(
                opponent.get_color(),
                self.move_history[-1].new,
            )
            _captured_piece_symbol = self.piece_symbol[self.move_history[-1].captured]
            captured_piece.set_img_filename(
                opponent.get_color()
                + (_captured_piece_symbol if _captured_piece_symbol != '' else 'P')
                + '.svg'
            )
            captured_piece.set_move_count(self.move_history[-1].captured_move_count)
            opponent.add_piece(captured_piece, self)

        self.move_history.pop(-1)
        return True


    def is_to_promote(self) -> bool:
        """Return True if there is a pawn that needs to promote, else False."""
        for piece in self.active_piece_list:
            if type(piece) is not Pawn:
                continue
            if piece.get_position()[1] == (7 if self.color == 'b' else 0):
                return True

        return False


    def promote(self, promotion_id: int, opponent: Player) -> Piece:
        """Perform pawn promotion.

        Find which pawn needs to promote.
        Promote it according to promotion_id (1->Queen, 2->Rook, 3->Knight, 4->Bishop).
        If there isn't a pawn in need of promotion a RuntimeError is raised.
        Remove the pawn from self.active_piece_list.
        Add the created piece to self.active_piece_list.
        Return the created piece after the promotion.
        """
        if promotion_id < 1 or promotion_id > 4:
            raise ValueError('promotion_id must be an integer between 1 and 4')

        for idx, piece in enumerate(self.active_piece_list):
            if type(piece) is not Pawn:
                continue
            if piece.get_position()[1] == (7 if self.color == 'b' else 0):
                piece_idx = idx
                break
        # No break
        else:
            raise RuntimeError("Invalid promotion request.")

        pos = self.active_piece_list[piece_idx].get_position()
        self.active_piece_list.pop(piece_idx)

        options = [Queen, Rook, Knight, Bishop]
        piece_symbol = 'QRNB'

        self.active_piece_list.append(
            options[promotion_id-1](
                self.color,
                pos,
                img_filename=self.color+piece_symbol[promotion_id-1]+'.svg',
            )
        )
        self.move_history_algebraic[-1] += '=' + piece_symbol[promotion_id-1]
        self.move_history[-1] = replace(
            self.move_history[-1],
            promoted_to=options[promotion_id-1],
        )
        if opponent.get_king().check_for_checks(
            ally=opponent,
            opponent=self,
            position=opponent.get_king().get_position(),
            color_to_move=opponent.get_color(),
        ):
            self.move_history_algebraic[-1] += '+'

        return self.active_piece_list[-1]


    def algebraic_verbosity_cleanup(
            self,
            verbose_notation: str,
            piece_to_move: Queen | Rook | Bishop | Knight,
            move: Position,
            opponent: Player,
    ) -> str:
        """Return the minimal differentiating notation for the piece that is to move.

        Has to run before the move is made.
        """
        if opponent.get_color() == self.color:
            raise ValueError('opponent.color cannot be the same as self.color')

        pieces_to_check = []
        for piece in self.active_piece_list:
            if (
                piece is piece_to_move
                or type(piece) is not type(piece_to_move)
            ):
                continue
            if move in piece.find_legal_moves(self, opponent, self.color):
                pieces_to_check.append(piece)

        x_diff_count = 0
        y_diff_count = 0
        for piece in pieces_to_check:
            if (
                piece.get_position()[0] != piece_to_move.get_position()[0]
            ):
                x_diff_count += 1
            if (
                piece.get_position()[1] != piece_to_move.get_position()[1]
            ):
                y_diff_count += 1

        if not pieces_to_check:                    # everything is unique
            differentiating_factor = ''
        elif x_diff_count == len(pieces_to_check): # x coordinate (file) is unique
            differentiating_factor = verbose_notation[1]
        elif y_diff_count == len(pieces_to_check): # y coordinate (rank) is unique
            differentiating_factor = verbose_notation[2]
        else:                                      # nothing is unique
            differentiating_factor = verbose_notation[1] + verbose_notation[2]

        return verbose_notation[0] + differentiating_factor + verbose_notation[3:]


    def has_selected_piece(self) -> bool:
        """Return True if there is a selected piece."""
        return bool(self.selected_piece)


    def remove_selection(self) -> None:
        """Set self.selected_piece = None."""
        if not self.has_selected_piece():
            return

        self.selected_piece.set_selected(False)
        self.selected_piece = None


    def get_selected_piece(self) -> Piece | None:
        """Return self.selected_piece."""
        return self.selected_piece


    def add_piece(self, new_piece: Piece, opponent: Player) -> None:
        """Add a new non-King piece to the player's active pieces.

        Use Player.add_king method to add a King.
        Requires the opponent Player object to perform validity checks.
        """
        if isinstance(new_piece, King):
            raise ValueError("Use the set_king method to set the king instead")
        if new_piece.get_color() != self.color:
            raise ValueError(
                "The color of the piece added must be the same color as the player"
            )

        for piece in self.active_piece_list + opponent.get_piece_objects():
            if piece.get_position() == new_piece.get_position():
                raise ValueError(
                    f"There is already a piece in position={new_piece.get_position()}"
                )

        self.active_piece_list.append(new_piece)


    def set_king(self, king: King, opponent: Player) -> None:
        """Add a King to self.active_piece_list.

        Requires opponent Player object to perform validity checks.
        """
        for piece in self.active_piece_list + opponent.get_piece_objects():
            if king.get_position() == piece.get_position():
                raise ValueError("There is already a piece in that position")

        if self.king is None:
            self.active_piece_list.append(king)
            self.king = king
            return

        for idx, piece in enumerate(self.active_piece_list):
            if isinstance(piece, King):
                self.active_piece_list[idx] = king
                break

        self.king = king


    def get_king(self) -> King | None:
        """Return the player's king."""
        return self.king


    def get_piece_img_filenames(self) -> list[str]:
        """Return a list of the image filenames of the active pieces."""
        img_filenames = [piece.get_img_filename() for piece in self.active_piece_list]
        return img_filenames


    def get_piece_objects(self) -> list[Piece]:
        """Return a list of the player's active pieces."""
        return self.active_piece_list


    def get_color(self) -> str:
        """Return self.color attribute."""
        return self.color


    @classmethod
    def clear_move_history_algebraic(cls) -> None:
        """Clear the algebraic history class attribute.

        Useful for starting new games.
        """
        cls.move_history_algebraic = []


    @classmethod
    def get_move_history_algebraic(cls) -> list[str]:
        """Return a copy of the algebraic move history."""
        return cls.move_history_algebraic.copy()


    @classmethod
    def clear_move_history(cls) -> None:
        """Clear the move_history class attribute.

        Useful for starting new games.
        """
        cls.move_history = []


    @classmethod
    def get_move_history(cls) -> list[MoveSnap]:
        """Return a copy of move_history."""
        return cls.move_history.copy()


class RandomPlayer(Player):
    """Player that plays random moves."""

    def check_for_piece_selection(self, position: Position) -> bool:
        """Reject manual piece selection."""
        return False


    def move_selected_piece(self, opponent: Player, position: Position) -> bool:
        """Reject manual piece movement."""
        return False


    def play_random_move(self, opponent: Player) -> bool:
        """Play a random legal move."""
        movable_pieces = []
        for piece in self.active_piece_list:
            if piece.find_legal_moves(self, opponent, self.color):
                movable_pieces.append(piece)

        if not movable_pieces:
            return False

        self.selected_piece = random.choice(movable_pieces)
        assert isinstance(self.selected_piece, Piece)

        random_move = random.choice(
            self.selected_piece.find_legal_moves(self, opponent, self.color)
        )
        self.selected_piece.set_selected(True)

        if not super().move_selected_piece(opponent, random_move):
            raise RuntimeError('random move generation failed')

        if self.is_to_promote():
            self.promote(random.randint(1, 4), opponent)

        return True


class GreedyRandomPlayer(Player):
    """Player that plays random moves prioritizing captures."""

    def check_for_piece_selection(self, position: Position) -> bool:
        """Reject manual piece selection."""
        return False


    def move_selected_piece(self, opponent: Player, position: Position) -> bool:
        """Reject manual piece movement."""
        return False


    def play_random_move(self, opponent: Player) -> bool:
        """Play a random capture if there is one, else a random legal move."""
        enemy_piece_pos: list[Position] = [
            piece.get_position() for piece in opponent.get_piece_objects()
        ]
        movable_pieces = []
        avail_captures: dict[Piece, list[Position]] = {}
        for piece in self.active_piece_list:
            piece_moves = piece.find_legal_moves(self, opponent, self.color)
            if not piece_moves:
                continue
            for move in piece_moves:
                if move not in enemy_piece_pos:
                    continue
                if piece not in avail_captures.keys():
                    avail_captures[piece] = []
                avail_captures[piece].append(move)
            if avail_captures:
                continue
            movable_pieces.append(piece)

        if not movable_pieces and not avail_captures:
            return False

        if avail_captures:
            movable_pieces = list(avail_captures.keys())


        self.selected_piece = random.choice(movable_pieces)
        assert isinstance(self.selected_piece, Piece)
        self.selected_piece.set_selected(True)

        if not avail_captures:
            random_move = random.choice(
                self.selected_piece.find_legal_moves(self, opponent, self.color)
            )
        else:
            random_move = random.choice(avail_captures[self.selected_piece])

        if not super().move_selected_piece(opponent, random_move):
            raise RuntimeError('random move generation failed')

        if self.is_to_promote():
            self.promote(random.randint(1, 4), opponent)

        return True

