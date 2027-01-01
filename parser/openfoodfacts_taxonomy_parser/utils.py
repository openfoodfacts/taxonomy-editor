import re
import unicodedata

import unidecode


def normalize_text(
    line: str,
    lang: str = "default",
    char: str = "-",
    stopwords: dict[str, list[str]] | None = None,
) -> str:
    """Normalize a string depending on the language code

    :param stopwords: associate a language code to a list of stopwords,
        stopwords will be removed from the normalized text.

        It should only be used while we are trying to extend synonym matching.
        Most of the time (computing entry id), you should not account for stopwords.
    """
    if stopwords is None:
        stopwords = {}

    # replace ’ (typographique quote) to simple quote '
    line = line.replace("’", "'")
    # removes parenthesis for roman numeral
    line = re.sub(r"\(([ivx]+)\)", r"\1", line, flags=re.I)

    line = unicodedata.normalize("NFC", line)

    # Removing accent
    if lang in ["fr", "ca", "es", "it", "nl", "pt", "sk", "en"]:
        line = re.sub(r"[¢£¤¥§©ª®°²³µ¶¹º¼½¾×‰€™]", char, line)
        line = unidecode.unidecode(line)

    # Lower case except if language in list
    if lang not in []:
        line = line.lower()

    # Changing unwanted character to "-"
    line = re.sub(r"[\u0000-\u0027\u200b]", char, line)
    line = re.sub(r"&\w+;", char, line)
    line = re.sub(
        r"[\s!\"#\$%&'()*+,\/:;<=>?@\[\\\]^_`{\|}~¡¢£¤¥¦§¨©ª«¬®¯°±²³´µ¶·¸¹º»¼½¾¿×ˆ˜–—‘’‚“”„†‡•…‰‹›€™\t]",  # noqa: E501
        char,
        line,
    )

    # Removing excess "-"
    line = re.sub(r"-+", char, line)
    line = line.strip(char)

    # Remove stopwords
    # Be careful, this must not be used to compute entry id
    if lang in stopwords:
        stopwords = stopwords[lang]
        line_surrounded_by_char = char + line + char
        for stopword in stopwords:
            line_surrounded_by_char = line_surrounded_by_char.replace(char + stopword + char, char)
        line = line_surrounded_by_char[1:-1]

    return line


def normalize_entry_id(raw_id: str) -> str:
    """Normalize an entry ID while preserving its language-code prefix."""
    raw_id = raw_id.strip()
    if ":" not in raw_id:
        return raw_id
    language_code, tag = raw_id.split(":", 1)
    return f"{language_code}:{normalize_text(tag, language_code)}"


# A language code, with an optional region (pt-br, zh_CN) or script (zh-hans).
# 4 letters subtags are only accepted after "-", because with "_"
# they could be a property name with a missing language code
_LANGUAGE_CODE_PREFIX = re.compile(r"[a-zA-Z]{2,3}([-_][a-zA-Z]{2,3}|-[a-zA-Z]{4})?:")


def normalize_language_code(language_code: str) -> str:
    return language_code.strip().replace("-", "_")


def format_language_code(language_code: str) -> str:
    return re.sub(r"_(?=[a-zA-Z]{4}(?:_|$))", "-", language_code)


def is_translation_line(line: str) -> bool:
    matching_prefix = _LANGUAGE_CODE_PREFIX.match(line)
    if not matching_prefix:
        return False
    return not _LANGUAGE_CODE_PREFIX.match(line[matching_prefix.end() :])  # noqa: E203


def normalize_filename(filename: str) -> str:
    """add the .txt extension if it is missing in the filename"""
    return filename + (".txt" if (len(filename) < 4 or filename[-4:] != ".txt") else "")


def get_project_name(taxonomy_name: str, branch_name: str) -> str:
    """Create a project name for given branch and taxonomy"""
    return "p_" + taxonomy_name + "_" + branch_name


def src_lines(src_lines_str: list[str] | None):
    if src_lines_str is None:
        return  # empty
    for line in src_lines_str:
        start, end = line.split(",")
        yield int(start), int(end)
