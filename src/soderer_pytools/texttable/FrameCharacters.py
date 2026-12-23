from .BorderType import BorderType

def getTopLeftCorner(borderTypeRight:BorderType, borderTypeBottom:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(BorderType.BlankBorder, borderTypeRight, borderTypeBottom, BorderType.BlankBorder, customerBorderCharacter)

def getTopRightCorner(borderTypeLeft:BorderType, borderTypeBottom:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(BorderType.BlankBorder, BorderType.BlankBorder, borderTypeBottom, borderTypeLeft, customerBorderCharacter)

def getBottomRightCorner(borderTypeTop:BorderType, borderTypeLeft:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(borderTypeTop, BorderType.BlankBorder, BorderType.BlankBorder, borderTypeLeft, customerBorderCharacter)

def getBottomLeftCorner(borderTypeTop:BorderType, borderTypeRight:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(borderTypeTop, borderTypeRight, BorderType.BlankBorder, BorderType.BlankBorder, customerBorderCharacter)

def getHorizontal(borderType:BorderType, customerBorderCharacter=None):
	if borderType == BorderType.AsciiBorder:
		return "-"
	elif borderType == BorderType.SingleLineBorder or borderType == BorderType.RoundSingleLineBorder:
		return "─"
	elif borderType == BorderType.DoubleLineBorder:
		return "═"
	elif borderType == BorderType.BlankBorder:
		return " "
	elif borderType == BorderType.NoBorder:
		return ""
	elif borderType == BorderType.CustomCharacterBorder:
		return customerBorderCharacter if customerBorderCharacter is not None else ""

def getVertical(borderType:BorderType, customerBorderCharacter=None):
	if borderType == BorderType.AsciiBorder:
		return "|"
	elif borderType == BorderType.SingleLineBorder or borderType == BorderType.RoundSingleLineBorder:
		return "│"
	elif borderType == BorderType.DoubleLineBorder:
		return "║"
	elif borderType == BorderType.BlankBorder:
		return " "
	elif borderType == BorderType.NoBorder:
		return ""
	elif borderType == BorderType.CustomCharacterBorder:
		return customerBorderCharacter if customerBorderCharacter is not None else ""

def getSplitLeft(borderTypeTop:BorderType, borderTypeBottom:BorderType, borderTypeRight:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(borderTypeTop, borderTypeRight, borderTypeBottom, BorderType.BlankBorder, customerBorderCharacter)

def getSplitRight(borderTypeTop:BorderType, borderTypeBottom:BorderType, borderTypeLeft:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(borderTypeTop, BorderType.BlankBorder, borderTypeBottom, borderTypeLeft, customerBorderCharacter)

def getSplitTop(borderTypeLeft:BorderType, borderTypeRight:BorderType, borderTypeBottom:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(BorderType.BlankBorder, borderTypeRight, borderTypeBottom, borderTypeLeft, customerBorderCharacter)

def getSplitBottom(borderTypeLeft:BorderType, borderTypeRight:BorderType, borderTypeTop:BorderType, customerBorderCharacter=None):
	return getSplitCrossing(borderTypeTop, borderTypeRight, BorderType.BlankBorder, borderTypeLeft, customerBorderCharacter)

def getSplitCrossing(borderTypeTop:BorderType, borderTypeRight:BorderType, borderTypeBottom:BorderType, borderTypeLeft:BorderType, customerBorderCharacter=None):
	if borderTypeTop == BorderType.NoBorder or borderTypeRight == BorderType.NoBorder or borderTypeBottom == BorderType.NoBorder or borderTypeLeft == BorderType.NoBorder:
		return ""
	elif borderTypeTop == BorderType.CustomCharacterBorder or borderTypeRight == BorderType.CustomCharacterBorder or borderTypeBottom == BorderType.CustomCharacterBorder or borderTypeLeft == BorderType.CustomCharacterBorder:
		return customerBorderCharacter if customerBorderCharacter is not None else ""
	elif borderTypeTop == BorderType.AsciiBorder or borderTypeRight == BorderType.AsciiBorder or borderTypeBottom == BorderType.AsciiBorder or borderTypeLeft == BorderType.AsciiBorder:
		return "+"
	elif borderTypeTop == BorderType.SingleLineBorder or borderTypeTop == BorderType.RoundSingleLineBorder:
		if borderTypeRight == BorderType.SingleLineBorder or borderTypeRight == BorderType.RoundSingleLineBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "┼"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╡"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "├"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╥"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╗"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╓"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "┴"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╛"
				elif borderTypeLeft == BorderType.BlankBorder:
					if borderTypeRight == BorderType.RoundSingleLineBorder and borderTypeTop == BorderType.RoundSingleLineBorder:
						return "╰"
					else:
						return "└"
		elif borderTypeRight == BorderType.DoubleLineBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╞"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╪"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╞"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╔"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╦"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╔"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╘"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╧"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╘"
		elif borderTypeRight == BorderType.BlankBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "┤"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╡"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "│"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╖"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╗"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "║"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					if borderTypeLeft == BorderType.RoundSingleLineBorder and borderTypeTop == BorderType.RoundSingleLineBorder:
						return "╯"
					else:
						return "┘"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╛"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "│"
	elif borderTypeTop == BorderType.DoubleLineBorder:
		if borderTypeRight == BorderType.SingleLineBorder or borderTypeRight == BorderType.RoundSingleLineBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╨"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╝"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╙"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╟"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╣"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╟"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╨"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╝"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╙"
		elif borderTypeRight == BorderType.DoubleLineBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╚"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╩"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╚"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╠"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╬"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╠"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╚"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╩"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╚"
		elif borderTypeRight == BorderType.BlankBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╜"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╝"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "║"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╢"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╣"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "║"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╜"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╝"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "║"
	elif borderTypeTop == BorderType.BlankBorder:
		if borderTypeRight == BorderType.SingleLineBorder or borderTypeRight == BorderType.RoundSingleLineBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "┬"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╕"
				elif borderTypeLeft == BorderType.BlankBorder:
					if borderTypeRight == BorderType.RoundSingleLineBorder and borderTypeBottom == BorderType.RoundSingleLineBorder:
						return "╭"
					else:
						return "┌"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╥"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╗"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╓"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "─"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "═"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "─"
		elif borderTypeRight == BorderType.DoubleLineBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╒"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╤"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╒"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╔"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╦"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "╔"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "═"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "═"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "═"
		elif borderTypeRight == BorderType.BlankBorder:
			if borderTypeBottom == BorderType.SingleLineBorder or borderTypeBottom == BorderType.RoundSingleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					if borderTypeLeft == BorderType.RoundSingleLineBorder and borderTypeBottom == BorderType.RoundSingleLineBorder:
						return "╮"
					else:
						return "┐"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╕"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "│"
			elif borderTypeBottom == BorderType.DoubleLineBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "╖"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "╗"
				elif borderTypeLeft == BorderType.BlankBorder:
					return "║"
			elif borderTypeBottom == BorderType.BlankBorder:
				if borderTypeLeft == BorderType.SingleLineBorder or borderTypeLeft == BorderType.RoundSingleLineBorder:
					return "─"
				elif borderTypeLeft == BorderType.DoubleLineBorder:
					return "═"
				elif borderTypeLeft == BorderType.BlankBorder:
					return " "
	return ""
