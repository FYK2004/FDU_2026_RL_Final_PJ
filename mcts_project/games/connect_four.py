"""Connect Four on a 6x7 board using compact Python integers as bitboards."""

from __future__ import annotations

from typing import Any

from .base import Game

WIDTH = 7
HEIGHT = 6
BITS_PER_COLUMN = 7  # six playable cells plus one sentinel bit

# State is (stones_of_player_0, stones_of_player_1, player_to_move).
CFState = tuple[int, int, int]

_COLUMN_PLAYABLE_MASK = (1 << HEIGHT) - 1
BOARD_MASK = sum(
    _COLUMN_PLAYABLE_MASK << (column * BITS_PER_COLUMN) for column in range(WIDTH)
)
_TOP_BITS = tuple(
    1 << (column * BITS_PER_COLUMN + HEIGHT - 1) for column in range(WIDTH)
)
_WIN_DIRECTIONS = (1, BITS_PER_COLUMN, BITS_PER_COLUMN - 1, BITS_PER_COLUMN + 1)


def _has_four(stones: int) -> bool:
    """Whether a bitboard contains four connected stones in a line."""

    for shift in _WIN_DIRECTIONS:
        pairs = stones & (stones >> shift)
        if pairs & (pairs >> (2 * shift)):
            return True
    return False


def _move_bit(occupied: int, column: int) -> int:
    """Bit corresponding to dropping a stone in ``column``."""

    if not 0 <= column < WIDTH:
        raise ValueError(f"column out of range: {column}")
    shift = column * BITS_PER_COLUMN
    column_occupied = (occupied >> shift) & _COLUMN_PLAYABLE_MASK
    free = (~column_occupied) & _COLUMN_PLAYABLE_MASK
    if free == 0:
        raise ValueError(f"column {column} is full")
    lowest_free = free & -free
    return lowest_free << shift


class ConnectFour(Game):
    """Standard 6x7 Connect Four, alternating turns starting with player 0."""

    width = WIDTH
    height = HEIGHT

    def initial_state(self) -> CFState:
        return (0, 0, 0)

    def current_player(self, state: CFState) -> int:
        return state[2]

    def winner(self, state: CFState) -> int | None:
        pos0, pos1, _player = state
        if _has_four(pos0):
            return 0
        if _has_four(pos1):
            return 1
        return None

    def is_terminal(self, state: CFState) -> bool:
        pos0, pos1, _player = state
        return self.winner(state) is not None or (pos0 | pos1) == BOARD_MASK

    def legal_actions(self, state: CFState) -> list[int]:
        if self.is_terminal(state):
            return []
        pos0, pos1, _player = state
        occupied = pos0 | pos1
        return [
            column
            for column in range(WIDTH)
            if not occupied & _TOP_BITS[column]
        ]

    def next_state(self, state: CFState, action: int) -> CFState:
        pos0, pos1, player = state
        occupied = pos0 | pos1
        bit = _move_bit(occupied, action)
        if player == 0:
            return (pos0 | bit, pos1, 1)
        return (pos0, pos1 | bit, 0)

    def render(self, state: Any) -> str:
        pos0, pos1, player = state
        lines: list[str] = []
        for row in range(HEIGHT - 1, -1, -1):
            cells: list[str] = []
            for column in range(WIDTH):
                bit = 1 << (column * BITS_PER_COLUMN + row)
                if pos0 & bit:
                    cells.append("X")
                elif pos1 & bit:
                    cells.append("O")
                else:
                    cells.append(".")
            lines.append(" ".join(cells))
        lines.append(" ".join(str(column) for column in range(WIDTH)))
        lines.append(f"(next player: {player})")
        return "\n".join(lines)

