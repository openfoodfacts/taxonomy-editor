import re
from enum import StrEnum
from typing import Any

from openfoodfacts_taxonomy_parser import utils as parser_utils
from pydantic import model_validator

from .base_models import BaseModel
from .types.datetime import DateTime


class NodeType(StrEnum):
    TEXT = "TEXT"
    SYNONYMS = "SYNONYMS"
    STOPWORDS = "STOPWORDS"
    ENTRY = "ENTRY"


class Header(BaseModel):
    pass


class Footer(BaseModel):
    pass


class EntryNodeCreate(BaseModel):
    name: str
    main_language_code: str


class ChildChanges(BaseModel):
    original: list[str]
    updated: list[str]


class EntryNode(BaseModel):
    id: str
    modified: float | None = None
    preceding_lines: list[str] = []
    main_language: str
    tags: dict[str, list[str]]
    tags_ids: dict[str, list[str]]
    properties: dict[str, str]
    comments: dict[str, list[str]]
    is_external: bool = False
    original_taxonomy: str | None = None

    @property
    def etag(self) -> str:
        """Match the editor's string representation of whole-second timestamps."""
        version = str(self.modified).removesuffix(".0") if self.modified is not None else "null"
        return f'"{version}"'

    def flat_dict(self) -> dict[str, Any]:
        """
        Flatten the EntryNode model into a single dictionary.
        """
        # Nested fields must not override the entry ID or other model fields.
        fields = self.model_dump(exclude={"tags", "tags_ids", "properties", "comments"})
        return {**self.tags, **self.tags_ids, **self.properties, **self.comments, **fields}

    def recompute_tags_ids(self):
        """Recompute the tags_ids dictionary based on the tags dictionary
        and the provided stopwords."""
        self.tags_ids = {}
        for key, values in self.tags.items():
            # Normalise tags and store them in tags_ids
            keys_language_code = key.split("_", 1)[1]
            normalised_value = []
            for value in values:
                normalised_value.append(parser_utils.normalize_text(value, keys_language_code))
            self.tags_ids["tags_ids" + key[4:]] = normalised_value

    def recompute_id(self):
        """Recompute id based on main_language and tag_ids

        You must ensure you called recompute_tags_ids() before calling this method if needed
        """
        main_tag_ids = self.tags_ids.get(f"tags_ids_{self.main_language}")
        if not main_tag_ids or not main_tag_ids[0]:
            raise ValueError(f"Missing translation for main language '{self.main_language}'.")
        self.id = f"{self.main_language}:{main_tag_ids[0]}"

    @model_validator(mode="before")
    @classmethod
    def construct_tags_and_properties_and_comments(cls, data: Any) -> Any:
        """
        Before model validation, construct tags, properties, and comments from the data dict.
        Usage docs: https://docs.pydantic.dev/latest/concepts/validators/#model-validators
        """
        if not isinstance(data, dict):
            return data

        # Sanity check keys
        for key in data.keys():
            if not re.match(r"^\w+$", key):
                raise ValueError("Invalid key: %s", key)

        is_tag_property_or_comment = (
            lambda key: key.startswith("tags_")
            or key.startswith("prop_")
            or key.endswith("_comments")
        )

        parsed_data = {
            key: value for key, value in data.items() if not is_tag_property_or_comment(key)
        }

        child_time = parsed_data.get("children_modified")
        entry_time = parsed_data.get("modified")
        if isinstance(child_time, (int, float)) and (
            entry_time is None or isinstance(entry_time, (int, float)) and child_time > entry_time
        ):
            parsed_data["modified"] = child_time
        parsed_data["tags"] = parsed_data.get("tags", {})
        parsed_data["tags_ids"] = parsed_data.get("tags_ids", {})
        parsed_data["properties"] = parsed_data.get("properties", {})
        parsed_data["comments"] = parsed_data.get("comments", {})

        for key, value in data.items():
            if value is None or value == []:
                continue
            if key.endswith("_comments"):
                parsed_data["comments"][key] = value
            elif key.startswith("tags_"):
                if "_ids_" in key:
                    parsed_data["tags_ids"][key] = value
                else:
                    parsed_data["tags"][key] = value
            elif key.startswith("prop_"):
                parsed_data["properties"][key] = value

        if parsed_data.get("main_language") is None and parsed_data.get("id"):
            parsed_data["main_language"] = parsed_data["id"].split(":", 1)[1]

        return parsed_data


class ErrorNode(BaseModel):
    id: str
    taxonomy_name: str
    branch_name: str
    created_at: DateTime
    warnings: list[str]
    errors: list[str]
