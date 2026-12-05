# TypeTrack - CS-27
# Dictionary API cache model
# ELEC4 Python Case Study Project

import re

from sqlalchemy.orm import validates

from extensions import db


class DictionaryCache(db.Model):
    """Stores cached external dictionary responses."""

    __tablename__ = "dictionary_cache"

    __table_args__ = (
        db.CheckConstraint(
            "length(word) BETWEEN 1 AND 64",
            name="ck_cache_word_length"
        ),

        db.CheckConstraint(
            "word = lower(trim(word))",
            name="ck_cache_normalized_word"
        ),

        db.CheckConstraint(
            "status IN ('found', 'not_found')",
            name="ck_cache_status"
        ),

        db.CheckConstraint(
            "status != 'found' OR "
            "(payload_json IS NOT NULL AND "
            "length(trim(payload_json)) > 0)",
            name="ck_cache_found_payload"
        ),

        db.CheckConstraint(
            "expires_at > fetched_at",
            name="ck_cache_expiration"
        ),
    )

    word = db.Column(
        db.String(64),
        primary_key=True
    )

    payload_json = db.Column(
        db.Text,
        nullable=True
    )

    status = db.Column(
        db.String(12),
        nullable=False
    )

    fetched_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        index=True
    )

    @validates("word")
    def normalize_word(self, key, value):
        """Validate and normalize a dictionary lookup word."""

        if not isinstance(value, str):
            raise ValueError("Dictionary word must be a string.")

        word = value.strip()

        if not re.fullmatch(r"[A-Za-z]{1,64}", word):
            raise ValueError(
                "Dictionary word must contain "
                "1 to 64 ASCII letters."
            )

        return word.lower()

    def __repr__(self):
        return (
            f"<DictionaryCache {self.word}: "
            f"{self.status}>"
        )
