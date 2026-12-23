from enum import Enum

class BorderType(Enum):
	NoBorder = -1
	BlankBorder = 0
	AsciiBorder = 1
	SingleLineBorder = 2
	RoundSingleLineBorder = 3
	DoubleLineBorder = 4
	CustomCharacterBorder = 5
