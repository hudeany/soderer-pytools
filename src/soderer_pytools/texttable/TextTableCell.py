from ..utilities import Utilities
from ..utilities import Colors
from .BorderType import BorderType
from .AlignmentHorizontal import AlignmentHorizontal
from .AlignmentVertical import AlignmentVertical

class TextTableCell:
	def __init__(self, content=None, cellBorderType=BorderType.SingleLineBorder, joinNextHorizontalCell=False, joinNextVerticalCell=False):
		self._content = content
		self._cellBorderTypeTop = cellBorderType
		self._cellBorderTypeBottom = cellBorderType
		self._cellBorderTypeLeft = cellBorderType
		self._cellBorderTypeRight = cellBorderType
		self._joinNextHorizontalCell = joinNextHorizontalCell
		self._alignmentHorizontal = AlignmentHorizontal.Left
		self._alignmentVertical = AlignmentVertical.Top
		self._marginHorizontal = 1
		self._marginVertical = 0
		self._cellColor = None

	def getContent(self):
		return self._content
	def setContent(self, content):
		self._content = content

	def getCellBorderTypeTop(self):
		return self._cellBorderTypeTop
	def getCellBorderTypeBottom(self):
		return self._cellBorderTypeBottom
	def getCellBorderTypeLeft(self):
		return self._cellBorderTypeLeft
	def getCellBorderTypeRight(self):
		return self._cellBorderTypeRight
	def setCellBorderType(self, cellBorderType):
		self._cellBorderTypeTop = cellBorderType
		self._cellBorderTypeBottom = cellBorderType
		self._cellBorderTypeLeft = cellBorderType
		self._cellBorderTypeRight = cellBorderType
	def setCellBorderTypeTop(self, cellBorderType):
		self._cellBorderTypeTop = cellBorderType
	def setCellBorderTypeBottom(self, cellBorderType):
		self._cellBorderTypeBottom = cellBorderType
	def setCellBorderTypeLeft(self, cellBorderType):
		self._cellBorderTypeLeft = cellBorderType
	def setCellBorderTypeRight(self, cellBorderType):
		self._cellBorderTypeRight = cellBorderType

	def isJoinNextHorizontalCell(self):
		return self._joinNextHorizontalCell
	def setJoinNextHorizontalCell(self, joinNextHorizontalCell):
		self._joinNextHorizontalCell = joinNextHorizontalCell

	def getMarginHorizontal(self):
		return self._marginHorizontal
	def setMarginHorizontal(self, marginHorizontal):
		self._marginHorizontal = marginHorizontal

	def getMarginVertical(self):
		return self._marginVertical
	def setMarginVertical(self, marginVertical):
		self._marginVertical = marginVertical

	def getAlignmentHorizontal(self) -> AlignmentHorizontal:
		return self._alignmentHorizontal
	def setAlignmentHorizontal(self, alignmentHorizontal):
		self._alignmentHorizontal = alignmentHorizontal

	def getAlignmentVertical(self) -> AlignmentVertical:
		return self._alignmentVertical
	def setAlignmentVertical(self, alignmentVertical):
		self._alignmentVertical = alignmentVertical

	def getCellColor(self):
		return self._cellColor
	def setCellColor(self, cellColor):
		self._cellColor = cellColor

	# returns int[height, width]
	def getContentDisplayDimensions(self):
		maxTextWidth = 0
		rows = 0
		if self._content is not None:
			for line in self._content.splitlines():
				maxTextWidth = max(maxTextWidth, Utilities.getTextDisplaySize(line))
				rows = rows + 1
		return (rows + self._marginVertical * 2, maxTextWidth + (2 * self._marginHorizontal))

	def getFormattedContentLine(self, lineIndex, overallWidth, overallHeight):
		formattedLine = ""

		if self._cellColor is not None:
			formattedLine += self._cellColor

		if self._content is not None:
			lines = self._content.splitlines()
			emptyTopLines = self._marginVertical
			if self._alignmentVertical == AlignmentVertical.Bottom:
				emptyTopLines = overallHeight - len(lines) - self._marginVertical
			elif self._alignmentVertical == AlignmentVertical.Center:
				availableEmptyLines = overallHeight - 2 * self._marginVertical - len(lines)
				emptyTopLines = self._marginVertical + (availableEmptyLines + 1) // 2
			if len(lines) > lineIndex - emptyTopLines and lineIndex >= emptyTopLines:
				line = lines[lineIndex - emptyTopLines]

				formattedLine += (self._marginHorizontal * " ")

				if self._alignmentHorizontal == AlignmentHorizontal.Right:
					formattedLine += (" " * (overallWidth - Utilities.getTextDisplaySize(line) - (2 * self._marginHorizontal)))
				elif self._alignmentHorizontal == AlignmentHorizontal.Center:
					availableEmptySpaces = overallWidth - Utilities.getTextDisplaySize(line) - (2 * self._marginHorizontal)
					formattedLine += (" " * ((availableEmptySpaces + 1) // 2))

				formattedLine += line
				if Utilities.containsFontControlCharacter(line):
					formattedLine += Colors.RESET
					if self._cellColor is not None:
						formattedLine += self._cellColor

				formattedLine += " " * (overallWidth - Utilities.getTextDisplaySize(formattedLine))
			else:
				formattedLine += " " * overallWidth
		else:
			formattedLine += " " * overallWidth

		if Utilities.containsFontControlCharacter(formattedLine):
			formattedLine += Colors.RESET

		return formattedLine
