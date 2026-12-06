"""Text layout."""

import os


def align_suffix(text, delim, column=None, spaces_after_delim=1):
    """Align the suffixes of lines in text, starting from the specified delim.

    Example: XXX
    """
    s = ''

    if column is None or column == 'auto':
        column = max(line.find(delim) for line in text.splitlines())
    elif column == 'previous':
        column = align_suffix.column_previous

    for line in text.splitlines():
        before, found, after = line.partition(delim)
        if not found:
            # no delimiter occurs
            s += before.rstrip() + os.linesep
        elif before.strip() == '':
            # no content before delimiter - leave as-is
            s += before + delim + after + os.linesep
        else:
            # align
            s += (
                before.rstrip().ljust(column)
                + delim
                + spaces_after_delim * ' '
                + after.strip()
                + os.linesep
            )

    align_suffix.column_previous = column
    return s


align_suffix.column_previous = None


FILTERS = {
    'align_suffix': align_suffix,
}
