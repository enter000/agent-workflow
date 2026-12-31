# A screen nobody drew

For a screen you lay out yourself: an admin page, a table, a dashboard, a card, a form. A mockup you made yourself counts, and so does a column, a figure or a mark added to such a screen: the whole screen is walked, not the addition. A screen a designer drew goes by its frames.

The miss it prevents: two tables of an internal admin were shipped, found unreadable and built again (16.12.2026). One had grown from six columns to ten in three days, by a mockup no designer had drawn.

## Walk it twice

On the sketch before code, and on the built page with real data, or mock data as long and as uneven as the real.

1. **At most five main columns or tiles** (Hick, Miller): the ones that answer the question the screen is opened with, and the task file names that question. The rest goes to the card, the detail page or a second block. A few things compared by many measures turn the table on its side: measures as rows, in blocks, the things as columns. (There: eleven columns and fifteen.)
2. **What can be clicked looks it** (Jakob, similarity): a row that opens something reacts as a whole, a link looks like a link, an action like a button, a label like neither. A line of text that explains where to click means the look has failed.
3. **One source, one block** (proximity, common region): figures of different origin or meaning stand apart, each block under its own heading. (There: twelve tiles in one grid, the tracker's figures mixed with the program's own.)
4. **Marks are rare** (von Restorff): count the marked cells. More than about one in ten: raise the threshold or drop the mark. (There: 20 of 54, and nothing stood out.)
5. **One form per column** (similarity): one unit and one precision, the total or the median in the same form. An empty value is one sign on the whole screen, and never a zero where nothing was measured.
6. **Clear without hover** (Miller): the unit and the meaning stand by the column's name or under it. A tooltip only adds detail, and a phone has none.

Done when Decisions in the task file has a line per walk with the counts (main columns, marked cells of all cells) and, for each rule the screen breaks, the reason it stays: `own screen, sketch: 6 columns (the sixth: the deadline people sort by), marks 2 of 40, the rest holds`. A rule broken without a reason is fixed before the code or the MR.
