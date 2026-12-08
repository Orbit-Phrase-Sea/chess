"""Entry point of the chess project."""

import os
import argparse

os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = 'hide'
import pygame

from constants import Display
from player import Player, RandomPlayer, GreedyRandomPlayer
from render_text import render_text
from pieces import King


class ChessApp:
    """Chess app abstraction."""

    history: list[tuple[int, list[str]]] = []
    player_codes: dict[str, Player] = {
        'h': Player,
        'r': RandomPlayer,
        'g': GreedyRandomPlayer,
    }


    def __init__(
            self,
            white_type: str='h',
        black_type: str='h',
            first_init: bool=True,
    ) -> None:
        """Chess app initial setup.

        player_codes is used to set the type of each player
        The first element sets white and the second black.
        """
        if white_type not in self.player_codes.keys():
            raise ValueError(
                f'white_type must be one of: {self.player_codes.keys()}'
            )
        if black_type not in self.player_codes.keys():
            raise ValueError(
                f'black_type must be one of: {self.player_codes.keys()}'
            )
        if first_init:
            pygame.init()
            pygame.display.set_caption('Chess')

            self.clock = pygame.time.Clock()
            self.screen = pygame.display.set_mode((Display.WIDTH, Display.HEIGHT))

            self.board = pygame.image.load(Display.BOARD_IMAGE_PATH)
            self.check_indicator = pygame.image.load(Display.CHECK_INDICATOR_IMAGE_PATH)
            self.white_type = white_type
            self.black_type = black_type
            self.score: list[int] = [0, 0]

        self.players: dict[str, Player] = {
                'w' : self.player_codes[self.white_type]('w'),
                'b' : self.player_codes[self.black_type]('b'),
                }

        # Set piece images
        self.set_piece_images()

        # Check for player without a king
        for player in self.players.values():
            if player.get_king() is None:
                raise RuntimeError(
                    f"""The first item of a player.active_piece_list must be a king.
                        \nFaulty player color: {player.get_color()}"""
                )

        self.color_to_move: str = 'w'
        self.opponent_color: str = 'b'
        self.outcome_text: str = ''
        self.game_over: bool = False
        self.display_change: bool = True
        self.promotion_in_progress: bool = False
        self.move_count: int = 0
        self.running: bool = True


    def set_piece_images(self, only_empty: bool=False) -> None:
        """Set piece images for players.

        If only_empty=True do not set images for pieces that already have one set.
        """
        for player in self.players.values():
            for piece in player.get_piece_objects():
                if only_empty and piece.get_img() is not None:
                    continue
                piece.set_img(
                    pygame.image.load(
                        os.path.join(
                            Display.PIECE_THEME_ROOT_PATH,
                            piece.get_img_filename(),
                        )
                    )
                )

    def handle_events(self) -> None:
        """Handle events."""
        for event in pygame.event.get():
            if ( # Quit
                event.type == pygame.QUIT
                or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE)
            ):
                self.running = False
                break

            if ( # Start new game
                self.game_over
                and event.type == pygame.KEYDOWN
                and event.key == pygame.K_SPACE
            ):
                self.running = False
                self.__init__(first_init=False)
                break

            if ( # Undo last move
                Player.get_move_history()
                and event.type == pygame.KEYDOWN
                and event.key == pygame.K_BACKSPACE
            ):
                self.color_to_move = self.opponent_color
                self.opponent_color = 'w' if self.opponent_color == 'b' else 'b'
                if not self.players[self.color_to_move].undo_last_move(
                    self.players[self.opponent_color]
                ):
                    self.color_to_move = self.opponent_color
                    self.opponent_color = 'w' if self.opponent_color == 'b' else 'b'
                    continue

                # Set piece images
                self.set_piece_images(only_empty=True)

                self.display_change = True
                self.move_count -= 1
                break

            if self.promotion_in_progress:
                if event.type != pygame.KEYDOWN:
                    continue

                # 1 = queen, 2 = rook, 3 = knight, 4 = bishop
                promotion_options = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]
                if event.key not in promotion_options:
                    continue
                self.display_change = True
                new_piece = self.players[self.color_to_move].promote(
                    promotion_options.index(event.key)+1,
                    self.players[self.opponent_color],
                )
                new_piece.set_img(
                    pygame.image.load(
                        os.path.join(
                            Display.PIECE_THEME_ROOT_PATH,
                            new_piece.get_img_filename(),
                        )
                    )
                )
                self.promotion_in_progress = False
                self.move_count += 1
                self.color_to_move = 'b' if self.move_count%2 else 'w'
                self.opponent_color = 'w' if self.move_count%2 else 'b'
                break

            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == pygame.BUTTON_LEFT
            ):
                self.display_change = True
                mouse_x, mouse_y = pygame.mouse.get_pos()
                square_position = (
                    int(mouse_x//(Display.WIDTH/8)),
                    int(mouse_y//(Display.HEIGHT/8)),
                )

                if (
                    not self.players[self.color_to_move].check_for_piece_selection(
                        square_position
                    )
                    and self.players[self.color_to_move].move_selected_piece(
                            self.players[self.opponent_color],
                            square_position,
                        )
                    ):
                        if self.players[self.color_to_move].is_to_promote():
                            self.promotion_in_progress = True
                            print(
                                'To promote press: 1 (Q), 2 (R), 3 (N), 4 (B)'
                            )
                            continue
                        self.move_count += 1
                        self.color_to_move = 'b' if self.move_count%2 else 'w'
                        self.opponent_color = 'w' if self.move_count%2 else 'b'


    def draw(self, in_check: bool, king: King) -> None:
        """Draw the current game state."""
        pygame.display.set_caption(
            f'Chess | {"white" if self.color_to_move=="w" else "black"} to play'
            + f' | move: {self.move_count//2+1}'
            + f' | {self.score[0]}-{self.score[1]} | round: {len(self.history)+1}'
            + (f' | {self.outcome_text}' if self.outcome_text else '')
        )

        self.screen.blit(self.board, (0, 0))

        if in_check:
            pos = king.get_position()
            pos = pos[0]*Display.WIDTH/8, pos[1]*Display.HEIGHT/8
            self.screen.blit(self.check_indicator, pos)

        for player in self.players.values():
            for piece in player.get_piece_objects():
                position = piece.get_position()
                position = (
                    position[0]*Display.WIDTH/8,
                    position[1]*Display.HEIGHT/8,
                )
                self.screen.blit(piece.get_img(), position)

        # Draw legal moves of selected piece
        selected_piece = self.players[self.color_to_move].get_selected_piece()
        if selected_piece is not None:
            for move in selected_piece.find_legal_moves(
                self.players['b'],
                self.players['w'],
                self.color_to_move,
            ):
                pygame.draw.circle(
                    self.screen,
                    (0, 255, 0),
                    ((.5+move[0])*Display.WIDTH/8, (.5+move[1])*Display.HEIGHT/8),
                    10,
                )

        if self.game_over:
            outcome_text_surface = render_text(self.outcome_text)
            self.screen.blit(
                outcome_text_surface,
                (
                    (Display.WIDTH-outcome_text_surface.get_width()) / 2,
                    (Display.HEIGHT-outcome_text_surface.get_height()) / 2,
                ),
            )

        self.display_change = False
        pygame.display.flip()


    def run(self) -> None:
        """Game loop."""
        while self.running:
            self.clock.tick(Display.FPS)

            # Event handler
            self.handle_events()

            if self.game_over:
                continue

            # Random player move
            if type(self.players[self.color_to_move]) in [RandomPlayer, GreedyRandomPlayer]:
                if self.players[self.color_to_move].play_random_move(
                    self.players[self.opponent_color]
                ):
                    self.move_count += 1
                    self.color_to_move = 'b' if self.move_count%2 else 'w'
                    self.opponent_color = 'w' if self.move_count%2 else 'b'
                    self.display_change = True
                if Player.get_move_history()[-1].promoted_to is not None:
                    self.set_piece_images(only_empty=True)

            # Check for check
            king = self.players[self.color_to_move].get_king()
            assert isinstance(king, King)

            in_check = king.check_for_checks(
                ally=self.players[self.color_to_move],
                opponent=self.players[self.opponent_color],
                position=king.get_position(),
                color_to_move=self.color_to_move,
            )
            if in_check:
                self.display_change = True

            for idx, piece in enumerate(
                self.players[self.color_to_move].get_piece_objects()
            ):
                if piece.find_legal_moves(
                    self.players['w'],
                    self.players['b'],
                    self.color_to_move,
                ):
                    break

            # No break
            # Game over, display result
            else:
                self.game_over = True
                if in_check:
                    winner_id = 1 if self.opponent_color == 'w' else -1
                    self.outcome_text = f"{'white' if winner_id == 1 else 'black'} won!"
                else:
                    winner_id = 0
                    self.outcome_text = 'stalemate'
                self.history.append(
                    (
                        winner_id,
                        Player.get_move_history_algebraic(),
                    )
                )
                if winner_id == 1:
                    self.score[0] += 1
                elif winner_id == -1:
                    self.score[1] += 1
                else:
                    self.score[0] += 0.5
                    self.score[1] += 0.5


                Player.clear_move_history_algebraic()

            # No need to draw anything
            if not self.display_change:
                continue

            # Draw
            self.draw(in_check, king)

        pygame.quit()


def main():
    """App entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--whitetype', default='h', help='The type of player for white')
    parser.add_argument('--blacktype', default='h', help='The type of player for black')
    args = parser.parse_args()
    ChessApp(white_type=args.whitetype, black_type=args.blacktype).run()

if __name__ == '__main__':
    main()

