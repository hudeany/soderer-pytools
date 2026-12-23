from typing import List
from .BorderType import BorderType
from .AlignmentHorizontal import AlignmentHorizontal
from . import FrameCharacters
from .TextTableCell import TextTableCell
from ..utilities import Colors

class TextTable:
	def __init__(self, borderType=BorderType.DoubleLineBorder, borderColor=None):
		self._cells:List[List[TextTableCell]] = [[]]
		self.setBorderType(borderType)
		self.setBorderColor(borderColor)
		self.setTopCaption(None)
		self.setBottomCaption(None)
		self._customOutterBorderCharacter = None
		self._customInnerBorderCharacter = None
		self._topCaption = None
		self._bottomCaption = None

	@staticmethod
	def createTable(rows, borderType=BorderType.SingleLineBorder):
		"""
		Creates a table of the given rows (list of lists of texts).
		"""
		return TextTable(borderType).setContent(rows)

	@staticmethod
	def createKeyValueTable(keyValueMap):
		"""
		Creates a table without borders, which shows each entry of the map in its own row.
		"""
		table = TextTable.createTable([[key, value] for key, value in keyValueMap.items()], BorderType.NoBorder)
		table.setAllCellBorderType(BorderType.NoBorder)
		return table

	def setBorderType(self, borderType):
		self._borderType = borderType
		if borderType == BorderType.CustomCharacterBorder:
			self._customOutterBorderCharacter = "*"
			self._customInnerBorderCharacter = "*"
		return self

	def setBorderColor(self, borderColor):
		self._borderColor = borderColor
		return self

	def setAllCellColor(self, cellColor):
		for row in self._cells:
			for cell in row:
				cell.setCellColor(cellColor)
		return self

	def setAllCellMargin(self, marginHorizontal=None, marginVertical=None):
		for row in self._cells:
			for cell in row:
				if marginHorizontal is not None:
					cell.setMarginHorizontal(marginHorizontal)
				if marginVertical is not None:
					cell.setMarginVertical(marginVertical)
		return self

	def setAllCellAlignment(self, cellAlignmentHorizontal=None, cellAlignmentVertical=None):
		for row in self._cells:
			for cell in row:
				if cellAlignmentHorizontal is not None:
					cell.setAlignmentHorizontal(cellAlignmentHorizontal)
				if cellAlignmentVertical is not None:
					cell.setAlignmentVertical(cellAlignmentVertical)
		return self

	def setAllCellBorderType(self, cellBorderType):
		for row in self._cells:
			for cell in row:
				cell.setCellBorderType(cellBorderType)
		return self

	def setColumnMargin(self, columnIndex, marginHorizontal=None, marginVertical=None):
		for row in self._cells:
			if marginHorizontal is not None:
				row[columnIndex].setMarginHorizontal(marginHorizontal)
			if marginVertical is not None:
				row[columnIndex].setMarginVertical(marginVertical)
		return self

	def setColumnAlignment(self, columnIndex, cellAlignmentHorizontal=None, cellAlignmentVertical=None):
		for row in self._cells:
			if cellAlignmentHorizontal is not None:
				row[columnIndex].setAlignmentHorizontal(cellAlignmentHorizontal)
			if cellAlignmentVertical is not None:
				row[columnIndex].setAlignmentVertical(cellAlignmentVertical)
		return self

	def setColumnBorderType(self, columnIndex, cellBorderType):
		for row in self._cells:
			row[columnIndex].setCellBorderType(cellBorderType)
		return self

	def setColumnCellColor(self, columnIndex, cellColor):
		for row in self._cells:
			row[columnIndex].setCellColor(cellColor)
		return self

	def setRowMargin(self, rowIndex, marginHorizontal=None, marginVertical=None):
		for cell in self._cells[rowIndex]:
			if marginHorizontal is not None:
				cell.setMarginHorizontal(marginHorizontal)
			if marginVertical is not None:
				cell.setMarginVertical(marginVertical)
		return self

	def setRowAlignment(self, rowIndex, cellAlignmentHorizontal=None, cellAlignmentVertical=None):
		for cell in self._cells[rowIndex]:
			if cellAlignmentHorizontal is not None:
				cell.setAlignmentHorizontal(cellAlignmentHorizontal)
			if cellAlignmentVertical is not None:
				cell.setAlignmentVertical(cellAlignmentVertical)
		return self

	def setRowBorderType(self, rowIndex, cellBorderType):
		for cell in self._cells[rowIndex]:
			cell.setCellBorderType(cellBorderType)
		return self

	def setRowCellColor(self, rowIndex, cellColor):
		for cell in self._cells[rowIndex]:
			cell.setCellColor(cellColor)
		return self

	def setBorderCharacter(self, borderCharacter, innerBorderCharacter=None):
		self.setBorderType(BorderType.CustomCharacterBorder)
		self.setAllCellBorderType(BorderType.CustomCharacterBorder)
		self._customOutterBorderCharacter = borderCharacter
		if innerBorderCharacter is None:
			self._customInnerBorderCharacter = borderCharacter
		else:
			self._customInnerBorderCharacter = innerBorderCharacter
		return self

	def setTopCaption(self, topCaption:str, alignmentHorizontal:AlignmentHorizontal=AlignmentHorizontal.Center):
		self._topCaption = topCaption
		self._topCaptionAlignmentHorizontal = alignmentHorizontal
		return self

	def setBottomCaption(self, bottomCaption:str, alignmentHorizontal:AlignmentHorizontal=AlignmentHorizontal.Center):
		self._bottomCaption = bottomCaption
		self._bottomCaptionAlignmentHorizontal = alignmentHorizontal
		return self

	def setContent(self, contentTexts):
		# Check amount of already existing rows and create new rows if needed
		neededRows = len(contentTexts)
		neededColumns = 0
		for row in contentTexts:
			neededColumns = max(neededColumns, len(row))

		if neededRows > len(self._cells):
			if len(self._cells) > 0:
				for i in range(0, neededRows - len(self._cells)):
					self._cells.append([TextTableCell() for _ in range(len(self._cells[0]))])
			else:
				for i in range(0, neededRows):
					self._cells.append([TextTableCell() for _ in range(neededColumns)])

		for row in self._cells:
			if neededColumns > len(row):
				for i in range(0, neededColumns - len(row)):
					row.append(TextTableCell())

		# Fill text contents in cells
		for rowIndex, row in enumerate(contentTexts):
			for columnIndex, contentText in enumerate(row):
				self._cells[rowIndex][columnIndex].setContent(contentText)
		return self

	def getCell(self, rowIndex, columnIndex) -> TextTableCell:
		return self._cells[rowIndex][columnIndex]

	def __str__(self):
		returnText = ""

		# Calculate cell bordertypes
		maxRowIndex = len(self._cells) - 1
		maxColumnIndex = len(self._cells[0]) - 1
		noBorderTypeInRows = [True] * len(self._cells)
		noBorderTypeInColumns = [True] * len(self._cells[0])

		for rowIndex, row in enumerate(self._cells):
			for columnIndex, cell in enumerate(row):
				# Calculate left and right bordertypes
				if rowIndex < maxRowIndex:
					cellUnderneath = self._cells[rowIndex + 1][columnIndex]
					commonBorderType = self.joinBorderTypes(cell.getCellBorderTypeBottom(), cellUnderneath.getCellBorderTypeTop())
					cell.setCellBorderTypeBottom(commonBorderType)
					cellUnderneath.setCellBorderTypeTop(commonBorderType)
					if commonBorderType != BorderType.NoBorder:
						noBorderTypeInRows[rowIndex] = False
				# Calculate top and bottom bordertypes
				if columnIndex < maxColumnIndex:
					cellNext = self._cells[rowIndex][columnIndex + 1]
					commonBorderType = self.joinBorderTypes(cell.getCellBorderTypeRight(), cellNext.getCellBorderTypeLeft())
					cell.setCellBorderTypeRight(commonBorderType)
					cellNext.setCellBorderTypeLeft(commonBorderType)
					if commonBorderType != BorderType.NoBorder:
						noBorderTypeInColumns[columnIndex] = False
		# Calculate crossing bordertypes
		for rowIndex, row in enumerate(self._cells):
			for columnIndex, cell in enumerate(row):
				if rowIndex < maxRowIndex and not noBorderTypeInRows[rowIndex] and cell.getCellBorderTypeBottom() == BorderType.NoBorder:
					cell.setCellBorderTypeBottom(BorderType.BlankBorder)
				if rowIndex > 0 and not noBorderTypeInRows[rowIndex - 1] and cell.getCellBorderTypeTop() == BorderType.NoBorder:
					cell.setCellBorderTypeTop(BorderType.BlankBorder)
				if columnIndex < maxColumnIndex and not noBorderTypeInColumns[columnIndex] and cell.getCellBorderTypeRight() == BorderType.NoBorder:
					cell.setCellBorderTypeRight(BorderType.BlankBorder)
				if columnIndex > 0 and not noBorderTypeInColumns[columnIndex - 1] and cell.getCellBorderTypeLeft() == BorderType.NoBorder:
					cell.setCellBorderTypeLeft(BorderType.BlankBorder)

		# Calculate maximum single cell dimensions
		maxCellColumnWidths = []
		maxCellRowHeights = []
		for row in self._cells:
			for rowIndex in range(len(row) - len(maxCellColumnWidths)):
				maxCellColumnWidths.append(0)
			maxCellRowHeight = 0
			for columnIndex, cell in enumerate(row):
				cellDimensions = cell.getContentDisplayDimensions()
				maxCellRowHeight = max(maxCellRowHeight, cellDimensions[0])
				if not cell.isJoinNextHorizontalCell():
					maxCellColumnWidths[columnIndex] = max(maxCellColumnWidths[columnIndex], cellDimensions[1])
			maxCellRowHeights.append(maxCellRowHeight)

		# Calculate column sizes for joined cells
		for calculateForSpanWidth in range(2, len(self._cells[0])):
			for rowIndex, row in enumerate(self._cells):
				for columnIndex, cell in enumerate(row):
					if cell.isJoinNextHorizontalCell():
						joinedCellDimensions = cell.getContentDisplayDimensions()
						joinedCellContentWidth = joinedCellDimensions[1]
						endColumnIndex = self._getEndColumnIndexOfHorizontalJoinedCell(row, columnIndex + 1)
						if endColumnIndex - columnIndex + 1 == calculateForSpanWidth:
							alreadyUsedWidth = 0
							for sumUpIndex in range(columnIndex, endColumnIndex):
								bordersize = 0
								if self._cells[rowIndex][sumUpIndex].getCellBorderTypeRight() != BorderType.NoBorder \
									or self._cells[rowIndex][sumUpIndex + 1].getCellBorderTypeRight() != BorderType.NoBorder:
									bordersize = 1
								alreadyUsedWidth += maxCellColumnWidths[sumUpIndex] + bordersize
							maxCellColumnWidths[endColumnIndex] = max(maxCellColumnWidths[endColumnIndex], joinedCellContentWidth - alreadyUsedWidth)

		# Top outter line
		if self._borderType != BorderType.NoBorder:
			topBorderLine = ""
			topBorderLine += FrameCharacters.getTopLeftCorner(
				self.joinBorderTypes(self._borderType, self.getCell(0, 0).getCellBorderTypeTop()),
				self.joinBorderTypes(self._borderType, self.getCell(0, 0).getCellBorderTypeLeft()),
				self._customOutterBorderCharacter)
			for columnIndex, maxCellColumnWidth in enumerate(maxCellColumnWidths):
				if columnIndex > 0:
					if self.getCell(0, columnIndex - 1).isJoinNextHorizontalCell():
						topBorderLine += FrameCharacters.getSplitTop(
							self.joinBorderTypes(self._borderType, self.getCell(0, columnIndex - 1).getCellBorderTypeTop()),
							self.joinBorderTypes(self._borderType, self.getCell(0, columnIndex).getCellBorderTypeTop()),
							BorderType.NoBorder,
							self._customOutterBorderCharacter)
					else:
						topBorderLine += FrameCharacters.getSplitTop(
							self.joinBorderTypes(self._borderType, self.getCell(0, columnIndex - 1).getCellBorderTypeTop()),
							self.joinBorderTypes(self._borderType, self.getCell(0, columnIndex).getCellBorderTypeTop()),
							self.getCell(0, columnIndex - 1).getCellBorderTypeRight(),
							self._customOutterBorderCharacter)
				topBorderLine += FrameCharacters.getHorizontal(self.joinBorderTypes(self._borderType, self.getCell(0, columnIndex).getCellBorderTypeTop()), self._customOutterBorderCharacter) * maxCellColumnWidth
			topBorderLine += FrameCharacters.getTopRightCorner(
				self.joinBorderTypes(self._borderType, self.getCell(0, maxColumnIndex).getCellBorderTypeTop()),
				self.joinBorderTypes(self._borderType, self.getCell(0, maxColumnIndex).getCellBorderTypeRight()),
				self._customOutterBorderCharacter)
			if self._topCaption is not None:
				topBorderLine = self.insertCaptionInLine(topBorderLine, self._topCaption, self._topCaptionAlignmentHorizontal)
			if self._borderColor is not None:
				topBorderLine = self._borderColor + topBorderLine + Colors.RESET
			returnText += topBorderLine + "\n"

		for rowIndex, rowHeight in enumerate(maxCellRowHeights):
			# Inner border line
			if rowIndex > 0 and self.getCell(rowIndex - 1, 0).getCellBorderTypeBottom() != BorderType.NoBorder:
				if self._borderColor is not None:
					returnText += self._borderColor
				splitLeft = FrameCharacters.getSplitLeft(
					self.joinBorderTypes(self._borderType, self.getCell(rowIndex - 1, 0).getCellBorderTypeLeft()),
					self.joinBorderTypes(self._borderType, self.getCell(rowIndex, 0).getCellBorderTypeLeft()),
					self.getCell(rowIndex - 1, 0).getCellBorderTypeBottom(),
					self._customOutterBorderCharacter)
				if splitLeft is not None:
					returnText += splitLeft
				if self._borderColor is not None:
					returnText += Colors.RESET
				for columnIndex, maxCellColumnWidth in enumerate(maxCellColumnWidths):
					if self._borderColor is not None:
						returnText += self._borderColor
					if columnIndex > 0:
						crossing = FrameCharacters.getSplitCrossing(
							BorderType.BlankBorder if self.getCell(rowIndex - 1, columnIndex - 1).isJoinNextHorizontalCell() else self.getCell(rowIndex - 1, columnIndex - 1).getCellBorderTypeRight(),
							self.getCell(rowIndex - 1, columnIndex).getCellBorderTypeBottom(),
							BorderType.BlankBorder if self.getCell(rowIndex, columnIndex - 1).isJoinNextHorizontalCell() else self.getCell(rowIndex, columnIndex - 1).getCellBorderTypeRight(),
							self.getCell(rowIndex - 1, columnIndex - 1).getCellBorderTypeBottom(),
							self._customInnerBorderCharacter)
						if crossing is not None:
							returnText += crossing
					returnText += FrameCharacters.getHorizontal(self.getCell(rowIndex - 1, columnIndex).getCellBorderTypeBottom(), self._customInnerBorderCharacter) * maxCellColumnWidth
					if self._borderColor is not None:
						returnText += Colors.RESET
				if self._borderColor is not None:
					returnText += self._borderColor
				splitRight = FrameCharacters.getSplitRight(
					self.joinBorderTypes(self._borderType, self.getCell(rowIndex - 1, maxColumnIndex).getCellBorderTypeRight()),
					self.joinBorderTypes(self._borderType, self.getCell(rowIndex, maxColumnIndex).getCellBorderTypeRight()),
					self.getCell(rowIndex - 1, maxColumnIndex).getCellBorderTypeBottom(),
					self._customOutterBorderCharacter)
				if splitRight is not None:
					returnText += splitRight
				if self._borderColor is not None:
					returnText += Colors.RESET
				returnText += "\n"

			# Text line
			for lineIndexWithinRow in range(0, rowHeight):
				for columnIndex, cell in enumerate(self._cells[rowIndex]):
					if columnIndex == 0 or not self._cells[rowIndex][columnIndex - 1].isJoinNextHorizontalCell():
						if self._borderColor is not None:
							returnText += self._borderColor
						if columnIndex == 0:
							returnText += FrameCharacters.getVertical(self.joinBorderTypes(self._borderType, self.getCell(rowIndex, 0).getCellBorderTypeLeft()), self._customOutterBorderCharacter)
						else:
							returnText += FrameCharacters.getVertical(self.getCell(rowIndex, columnIndex - 1).getCellBorderTypeRight(), self._customInnerBorderCharacter)
						if self._borderColor is not None:
							returnText += Colors.RESET
						if cell.isJoinNextHorizontalCell():
							endColumnIndex = self._getEndColumnIndexOfHorizontalJoinedCell(self._cells[rowIndex], columnIndex + 1)
							cellWidthToFill = 0
							for sumUpIndex in range(columnIndex, endColumnIndex):
								bordersize = 0
								if self._cells[rowIndex][sumUpIndex].getCellBorderTypeRight() != BorderType.NoBorder \
									or self._cells[rowIndex][sumUpIndex + 1].getCellBorderTypeRight() != BorderType.NoBorder:
									bordersize = 1
								cellWidthToFill += maxCellColumnWidths[sumUpIndex] + bordersize
							cellWidthToFill += maxCellColumnWidths[endColumnIndex]
						else:
							cellWidthToFill = maxCellColumnWidths[columnIndex]
						returnText += cell.getFormattedContentLine(lineIndexWithinRow, cellWidthToFill, maxCellRowHeights[rowIndex])
					if columnIndex == maxColumnIndex:
						if self._borderColor is not None:
							returnText += self._borderColor
						returnText += FrameCharacters.getVertical(self.joinBorderTypes(self._borderType, self.getCell(rowIndex, maxColumnIndex).getCellBorderTypeRight()), self._customOutterBorderCharacter)
						if self._borderColor is not None:
							returnText += Colors.RESET
						returnText += "\n"

		# Bottom outter line
		if self._borderType != BorderType.NoBorder:
			bottomBorderLine = ""
			bottomBorderLine += FrameCharacters.getBottomLeftCorner(
				self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, 0).getCellBorderTypeBottom()),
				self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, 0).getCellBorderTypeLeft()),
				self._customOutterBorderCharacter)
			for columnIndex, maxCellColumnWidth in enumerate(maxCellColumnWidths):
				if columnIndex > 0:
					if self.getCell(maxRowIndex, columnIndex - 1).isJoinNextHorizontalCell():
						bottomBorderLine += FrameCharacters.getSplitBottom(
							self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, columnIndex - 1).getCellBorderTypeBottom()),
							self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, columnIndex).getCellBorderTypeBottom()),
							BorderType.NoBorder,
							self._customOutterBorderCharacter)
					else:
						bottomBorderLine += FrameCharacters.getSplitBottom(
							self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, columnIndex - 1).getCellBorderTypeBottom()),
							self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, columnIndex).getCellBorderTypeBottom()),
							self.getCell(maxRowIndex, columnIndex - 1).getCellBorderTypeRight(),
							self._customOutterBorderCharacter)
				bottomBorderLine += FrameCharacters.getHorizontal(self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, columnIndex).getCellBorderTypeBottom()), self._customOutterBorderCharacter) * maxCellColumnWidth
			bottomBorderLine += FrameCharacters.getBottomRightCorner(
				self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, maxColumnIndex).getCellBorderTypeBottom()),
				self.joinBorderTypes(self._borderType, self.getCell(maxRowIndex, maxColumnIndex).getCellBorderTypeRight()),
				self._customOutterBorderCharacter)
			if self._bottomCaption is not None:
				bottomBorderLine = self.insertCaptionInLine(bottomBorderLine, self._bottomCaption, self._bottomCaptionAlignmentHorizontal)
			if self._borderColor is not None:
				bottomBorderLine = self._borderColor + bottomBorderLine + Colors.RESET
			returnText += bottomBorderLine + "\n"

		return returnText

	def _getEndColumnIndexOfHorizontalJoinedCell(self, row:List[TextTableCell], columnIndex:int):
		if not row[columnIndex].isJoinNextHorizontalCell():
			return columnIndex
		else:
			return self._getEndColumnIndexOfHorizontalJoinedCell(row, columnIndex + 1)

	def joinBorderTypes(self, bordertype1, bordertype2):
		if bordertype1.value < bordertype2.value:
			return bordertype2
		else:
			return bordertype1

	def insertCaptionInLine(self, borderLine, captionText, captionAlignmentHorizontal):
		if len(captionText) > len(borderLine) - 4:
			captionText = captionText[0:len(borderLine) - 5] + "…"
		if captionAlignmentHorizontal == AlignmentHorizontal.Left:
			startIndex = 2
		elif captionAlignmentHorizontal == AlignmentHorizontal.Center:
			startIndex = int((len(borderLine) - 4 - len(captionText)) / 2) + 2
		elif captionAlignmentHorizontal == AlignmentHorizontal.Right:
			startIndex = len(borderLine) - 2 - len(captionText)
		if "═" in borderLine:
			borderLine = borderLine[0:startIndex - 1] + "╡" + captionText + "╞" + borderLine[startIndex + 1 + len(captionText):]
		elif "─" in borderLine:
			borderLine = borderLine[0:startIndex - 1] + "┤" + captionText + "├" + borderLine[startIndex + 1 + len(captionText):]
		else:
			borderLine = borderLine[0:startIndex - 1] + " " + captionText + " " + borderLine[startIndex + 1 + len(captionText):]
		return borderLine
