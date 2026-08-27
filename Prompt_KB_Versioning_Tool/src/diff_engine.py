import difflib


def generate_diff(old_content, new_content):
    """
    Compare two versions and return a readable text diff.
    """

    old_lines = old_content.splitlines()
    new_lines = new_content.splitlines()

    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile="Old Version",
        tofile="New Version",
        lineterm=""
    )

    return "\n".join(diff)